"""
UrbanVerse - AI Engine Services Package
Phase 8: Centralized Generative AI Integration (Groq Python SDK).
"""

from .groq_client import GroqClientService, get_groq_client, is_groq_configured
from .prompt_builder import AIPromptBuilder
from .response_parser import AIResponseParser
from .key_manager import (
    RECOMMENDED_MODELS,
    mask_key,
    get_current_api_key_info,
    verify_groq_api_key,
    update_env_file,
)

__all__ = [
    "GroqClientService",
    "get_groq_client",
    "is_groq_configured",
    "AIPromptBuilder",
    "AIResponseParser",
    "AIOrchestrator",
    "RECOMMENDED_MODELS",
    "mask_key",
    "get_current_api_key_info",
    "verify_groq_api_key",
    "update_env_file",
]


def __getattr__(name: str):
    if name == "AIOrchestrator":
        from .ai_orchestrator import AIOrchestrator
        return AIOrchestrator
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
