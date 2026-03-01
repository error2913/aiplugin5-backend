import os
from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm

# 从环境变量读取
model_name = os.getenv("MODEL", "")
api_base_url = os.getenv("API_BASE_URL", "")
api_key = os.getenv("API_KEY", "")

# 创建LiteLlm客户端，只需传入model名称
# API密钥和地址会自动从环境变量 OPENAI_API_KEY 和 OPENAI_API_BASE 获取
model_client = LiteLlm(
    model=model_name,
    api_base=api_base_url,
    api_key=api_key,
)

# 创建Agent
root_agent = Agent(
    name="root_agent",
    model=model_client,
    description="test",
    instruction="回答任何问题",
)