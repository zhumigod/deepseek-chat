"""全局配置：全部通过环境变量 / .env 注入，见根目录 .env.example。"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 数据库（生产为 MySQL，本地冒烟测试可覆盖为 sqlite）
    database_url: str = "mysql+pymysql://deepseek:deepseek123@localhost:3306/deepseek_chat?charset=utf8mb4"

    # JWT
    jwt_secret: str = "change-me-in-production"
    jwt_expire_minutes: int = 60 * 24 * 7

    # DeepSeek 开放平台（兼容 OpenAI 协议）
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_api_key: str = ""  # 服务端兜底 Key；用户可在页面「更换 API Key」覆盖

    # 页面模型下拉框 -> 真实 API model id 的映射（可指向课程网关模型）
    model_flash: str = "deepseek-chat"      # DeepSeek-V4.1-Flash
    model_v4_pro: str = "deepseek-chat"     # DeepSeek-V4-Pro
    model_thinking: str = "deepseek-reasoner"  # 开启「深度思考」时使用

    # 联网搜索提供方：auto(bing→duckduckgo 回退) / bing / duckduckgo / tavily / bocha
    search_provider: str = "auto"
    tavily_api_key: str = ""
    bocha_api_key: str = ""

    cors_origins: str = "*"


settings = Settings()
