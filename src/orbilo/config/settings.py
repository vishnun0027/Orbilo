"""Orbilo application settings.

Loads configuration from environment variables with validation.
Secrets are NEVER hardcoded — see .env.example for required vars.
"""

import logging
import secrets

from pydantic_settings import BaseSettings


logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Groq
    groq_api_key: str = ""

    # Supabase
    supabase_url: str = ""
    supabase_key: str = ""

    # Mem0
    mem0_api_key: str = ""

    # GitHub (optional)
    github_token: str = ""

    # App
    app_host: str = "127.0.0.1"  # TODO(security): Never bind to 0.0.0.0 in dev
    app_port: int = 8000
    debug: bool = False
    user_id: str = "vishnu"  # Single-user app, used for Mem0 scoping

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    def validate_required(self) -> None:
        """Validate that required secrets are present.

        In production, missing secrets should cause a hard failure.
        In development, generate ephemeral values and warn.
        """
        missing = []
        if not self.groq_api_key:
            missing.append("GROQ_API_KEY")
        if not self.supabase_url:
            missing.append("SUPABASE_URL")
        if not self.supabase_key:
            missing.append("SUPABASE_KEY")

        if missing:
            msg = f"Missing required environment variables: {', '.join(missing)}"
            if not self.debug:
                raise RuntimeError(msg)
            logger.warning(
                "%s. Running in debug mode with limited functionality.", msg
            )


# Singleton
settings = Settings()
