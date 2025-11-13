from __future__ import annotations
from dotenv import load_dotenv
from pydantic_settings import BaseSettings
from pydantic import Field

# Load .env automatically for local runs
load_dotenv()

class Settings(BaseSettings):
    # --- Jira settings ---
    jira_base_url: str = Field(..., alias="JIRA_BASE_URL")
    jira_email: str = Field(..., alias="JIRA_EMAIL")
    jira_api_token: str = Field(..., alias="JIRA_API_TOKEN")
    jira_project_key: str = Field(..., alias="JIRA_PROJECT_KEY")

    # --- AI provider selection ---
    ai_provider: str = Field(default="local", alias="AI_PROVIDER")

    # --- OpenAI (optional; not used when AI_PROVIDER=local) ---
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str | None = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")

    # --- Local model settings ---
    local_model_provider: str | None = Field(default="ollama", alias="LOCAL_MODEL_PROVIDER")
    local_model_name: str | None = Field(default="codellama:7b-instruct", alias="LOCAL_MODEL_NAME")
    local_model_api: str | None = Field(default="http://localhost:11434/api/generate", alias="LOCAL_MODEL_API")

    # --- General tuning ---
    model_temperature: float = Field(default=0.1, alias="MODEL_TEMPERATURE")
    model_max_tokens: int = Field(default=2048, alias="MODEL_MAX_TOKENS")

    class Config:
        populate_by_name = True
        env_file = ".env"

def get_settings() -> Settings:
    return Settings()
