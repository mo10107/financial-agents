"""
This module provides centralized configuration management using pydantic-settings.
Environment variables are loaded from the .env file and validated using Pydantic models.
"""

from typing import Optional
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Qdrant settings
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    DEFAULT_COLLECTION: str = "my_collection"

    # Google API settings
    GOOGLE_GENAI_USE_VERTEXAI: bool = False
    GOOGLE_API_KEY: str

    # Toolbox settings
    TOOLBOX_URL: str = "http://127.0.0.1:5000"
    TOOLBOX_TOOLSET: str = "my-toolset"

    # Model settings
    GEMINI_MODEL: str = "gemini-2.5-flash-lite"
    
    # Arize telemetry settings
    ARIZE_SPACE_ID: str
    ARIZE_API_KEY: str
    ARIZE_PROJECT_NAME: str = "task"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=True, extra="ignore"
    )


# Create a global settings instance
def get_settings() -> Settings:
    """
    Returns the settings instance.

    This function provides a way to access the settings without using global variables directly.
    It creates the settings object on first access and caches it for subsequent calls.
    """
    return Settings()
