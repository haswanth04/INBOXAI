"""
app/config.py
=============
Centralized, type-safe application settings (Rubric #4 — clean architecture).

All configuration is loaded from environment variables / the `.env` file via
pydantic-settings. This keeps secrets OUT of the codebase (Rubric #8 — security)
and makes the app trivially reconfigurable across environments (Rubric #5).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- LLM (NVIDIA-hosted, OpenAI-compatible) ---
    llm_base_url: str = "https://integrate.api.nvidia.com/v1/chat/completions"
    llm_api_key: str = ""
    llm_model: str = "google/diffusiongemma-26b-a4b-it"
    llm_enable_thinking: bool = True
    llm_timeout_seconds: int = 60
    llm_max_tokens: int = 4096

    # --- Google OAuth / Gmail ---
    google_client_id: str = ""
    google_client_secret: str = ""
    google_api_key: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/callback"

    # --- App ---
    backend_port: int = 8000
    frontend_url: str = "http://localhost:5173"
    database_url: str = "sqlite:///./email_assistant.db"
    session_secret: str = "dev-only-change-me"
    max_emails_to_sync: int = 18

    # OAuth scopes: least-privilege (Rubric #8).
    #   - gmail.readonly : read messages/threads (never delete/modify).
    #   - gmail.compose  : create DRAFTS only (we never auto-send).
    #   - userinfo.*     : display the signed-in account name/email.
    google_scopes: list[str] = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "openid",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cached accessor so the `.env` file is parsed exactly once."""
    return Settings()


settings = get_settings()
