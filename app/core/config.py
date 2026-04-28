from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Monday BI Agent"
    environment: str = "development"
    monday_mcp_url: str = ""
    monday_mcp_auth_token: str = ""
    monday_integration_mode: str = "api"
    monday_api_url: str = "https://api.monday.com/v2"
    monday_workspace_id: str = ""
    monday_list_tool_name: str = "monday_list_board_items"
    deals_board_id: str = ""
    work_orders_board_id: str = ""
    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    max_items_per_board: int = 500
    mongodb_atlas_url: str = ""
    mongodb_database_name: str = "monday_bi_agent"
    chat_history_collection_name: str = "chat_history"
    frontend_origin: str = "http://localhost:5173"
    frontend_origins: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
