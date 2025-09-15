"""
Configuration management for AI Study Buddy using pydantic-settings.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator, ConfigDict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # LLM Configuration
    llm_provider: str = Field(default="openai", description="LLM provider")
    llm_api_key: str = Field(..., description="API key for the LLM provider")
    llm_model: str = Field(default="gpt-4o-mini", description="Model name to use")
    llm_base_url: str = Field(
        default="https://api.openai.com/v1", 
        description="Base URL for the LLM API"
    )
    
    # Mem0 Configuration
    mem0_api_key: Optional[str] = Field(
        default=None, 
        description="Mem0 API key for memory management"
    )
    mem0_base_url: str = Field(
        default="https://api.mem0.ai", 
        description="Base URL for Mem0 API"
    )
    
    # LangFuse Configuration  
    langfuse_secret_key: Optional[str] = Field(
        default=None,
        description="LangFuse secret key for tracing"
    )
    langfuse_public_key: Optional[str] = Field(
        default=None,
        description="LangFuse public key for tracing"
    )
    langfuse_host: str = Field(
        default="https://cloud.langfuse.com",
        description="LangFuse host URL"
    )
    
    # n8n Webhook Configuration
    n8n_webhook_study_plan_url: Optional[str] = Field(
        default=None,
        description="n8n webhook URL for study plan generation"
    )
    n8n_webhook_quiz_url: Optional[str] = Field(
        default=None,
        description="n8n webhook URL for quiz generation"
    )
    n8n_webhook_summary_url: Optional[str] = Field(
        default=None,
        description="n8n webhook URL for lesson summary"
    )
    
    # Telegram Bot Configuration
    telegram_bot_token: Optional[str] = Field(
        default=None,
        description="Telegram bot token for bot API"
    )
    
    # Application Configuration
    app_env: str = Field(default="development", description="Application environment")
    log_level: str = Field(default="INFO", description="Logging level")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Rate limiting configuration
    max_requests_per_minute: int = Field(
        default=10, 
        description="Maximum requests per minute per user"
    )
    
    @field_validator("llm_api_key")
    @classmethod
    def validate_llm_api_key(cls, v):
        """Ensure LLM API key is not empty."""
        if not v or v.strip() == "":
            raise ValueError("LLM API key cannot be empty")
        return v
    
    @field_validator("llm_model")
    @classmethod
    def validate_llm_model(cls, v):
        """Validate LLM model format."""
        if not v or v.strip() == "":
            raise ValueError("LLM model cannot be empty")
        return v

    def validate_integrations(self) -> dict:
        """
        Validate which integrations are properly configured.
        
        Returns:
            Dictionary with integration status
        """
        integrations = {
            "mem0": bool(self.mem0_api_key),
            "langfuse": bool(self.langfuse_secret_key and self.langfuse_public_key),
            "n8n_study_plan": bool(self.n8n_webhook_study_plan_url),
            "n8n_quiz": bool(self.n8n_webhook_quiz_url),
            "n8n_summary": bool(self.n8n_webhook_summary_url),
            "telegram": bool(self.telegram_bot_token)
        }
        return integrations


def load_settings() -> Settings:
    """Load settings with proper error handling and environment loading."""
    # Load environment variables from .env file
    load_dotenv()
    
    try:
        return Settings()
    except Exception as e:
        error_msg = f"Failed to load settings: {e}"
        if "llm_api_key" in str(e).lower():
            error_msg += "\nMake sure to set LLM_API_KEY in your .env file"
        raise ValueError(error_msg) from e


# Global settings instance
try:
    settings = load_settings()
    
    # Set up Langfuse environment variables immediately after settings load
    if settings.langfuse_secret_key and settings.langfuse_public_key:
        os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
        os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
        os.environ["LANGFUSE_HOST"] = settings.langfuse_host
        
except Exception:
    # For testing, create settings with dummy values
    import os
    os.environ.setdefault("LLM_API_KEY", "test_key")
    settings = Settings()