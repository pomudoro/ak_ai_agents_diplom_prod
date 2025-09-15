"""
Model provider configuration for AI Study Buddy.
Based on main_agent_reference pattern with LangFuse tracing support.
"""

import os
from typing import Optional
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.models.openai import OpenAIModel
from .settings import settings

# Langfuse environment variables are set in settings.py


def get_llm_model(model_choice: Optional[str] = None) -> OpenAIModel:
    """
    Get LLM model configuration with LangFuse tracing support.
    
    Args:
        model_choice: Optional override for model choice
    
    Returns:
        Configured OpenAI-compatible model with tracing
    """
    llm_choice = model_choice or settings.llm_model
    base_url = settings.llm_base_url
    api_key = settings.llm_api_key
    
    # Create provider based on configuration
    provider = OpenAIProvider(base_url=base_url, api_key=api_key)
    
    return OpenAIModel(llm_choice, provider=provider)


def get_model_info() -> dict:
    """
    Get information about current model configuration.
    
    Returns:
        Dictionary with model configuration info
    """
    integrations = settings.validate_integrations()
    
    return {
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "llm_base_url": settings.llm_base_url,
        "app_env": settings.app_env,
        "debug": settings.debug,
        "integrations_enabled": integrations,
        "langfuse_enabled": integrations["langfuse"],
        "mem0_enabled": integrations["mem0"],
        "n8n_enabled": any([
            integrations["n8n_study_plan"],
            integrations["n8n_quiz"], 
            integrations["n8n_summary"]
        ])
    }


def validate_llm_configuration() -> bool:
    """
    Validate that LLM configuration is properly set.
    
    Returns:
        True if configuration is valid
    """
    try:
        # Check if we can create a model instance
        get_llm_model()
        return True
    except Exception as e:
        print(f"LLM configuration validation failed: {e}")
        return False


def validate_integrations() -> dict:
    """
    Validate external service integrations.
    
    Returns:
        Dictionary with validation results for each integration
    """
    return settings.validate_integrations()