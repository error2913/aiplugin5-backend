from pathlib import Path
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types as genai_types

# 加载环境变量（.env 文件位于 ./.env）
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

# 从 agent 包导入你的 root_agent
from root_agent.agent import root_agent

# ==================== ADK 核心组件 ====================
APP_NAME = "my_adk_agent"

# 1. 会话服务（短期记忆）
session_service = InMemorySessionService()

# 4. 创建 Runner
runner = Runner(
    app_name=APP_NAME,
    agent=root_agent,
    session_service=session_service,
)

# ==================== FastAPI 初始化 ====================
app = FastAPI(title="My ADK Agent API")

# ==================== 请求/响应模型 ====================
class CreateSessionRequest(BaseModel):
    user_id: str

class CreateSessionResponse(BaseModel):
    user_id: str
    session_id: str

class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str

class ChatResponse(BaseModel):
    user_id: str
    session_id: str
    reply: str

# ==================== API 路由 ====================
@app.post("/session", response_model=CreateSessionResponse)
async def create_session(req: CreateSessionRequest):
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=req.user_id,
        state={},
    )
    return CreateSessionResponse(
        user_id=req.user_id,
        session_id=session.id,
    )

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    user_content = genai_types.Content(
        role="user",
        parts=[genai_types.Part.from_text(text=req.message)],
    )

    reply_chunks = []
    try:
        async for event in runner.run_async(
            user_id=req.user_id,
            session_id=req.session_id,
            new_message=user_content,
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        reply_chunks.append(part.text)
            if event.is_final_response():
                break
    except Exception as e:
        if "session" in str(e).lower() and "not found" in str(e).lower():
            raise HTTPException(status_code=404, detail="会话不存在")
        raise HTTPException(status_code=500, detail=f"Agent调用失败: {e}")

    reply_text = "".join(reply_chunks).strip() or "（无返回内容）"
    return ChatResponse(
        user_id=req.user_id,
        session_id=req.session_id,
        reply=reply_text,
    )

# ==================== 启动入口 ====================
if __name__ == "__main__":
    uvicorn.run("test:app", host="0.0.0.0", port=8000, reload=True)