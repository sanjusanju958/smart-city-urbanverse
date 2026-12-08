"""
UrbanVerse - Groq Client Service
Phase 8: Official Groq Python SDK Integration with Timeout, Retries, and Telemetry.
"""

import os
import time
import logging
from typing import Dict, Any, List, Optional
from django.conf import settings

logger = logging.getLogger("ai_engine")

try:
    import groq
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    groq = None
    Groq = None


def is_groq_configured() -> bool:
    """
    Checks if the Groq API key is configured in settings or environment.
    Never exposes the key itself.
    """
    api_key = getattr(settings, "GROQ_API_KEY", None)
    if api_key is None:
        api_key = os.getenv("GROQ_API_KEY", "")
    api_key = str(api_key).strip()
    return bool(api_key and not api_key.startswith("your_") and len(api_key) > 10)


def get_groq_client() -> Optional[Any]:
    """
    Returns an initialized Groq SDK client instance or None if not configured.
    """
    if not GROQ_AVAILABLE or not is_groq_configured():
        return None

    api_key = getattr(settings, "GROQ_API_KEY", "") or os.getenv("GROQ_API_KEY", "")
    timeout = getattr(settings, "GROQ_TIMEOUT_SECONDS", 30)
    max_retries = getattr(settings, "GROQ_MAX_RETRIES", 2)

    return Groq(
        api_key=api_key.strip(),
        timeout=timeout,
        max_retries=max_retries,
    )


class GroqClientService:
    """
    Centralized execution wrapper for Groq generative AI chat completions.
    Manages error categorization, latency tracking, token accounting, and safe degradation.
    """

    @classmethod
    def execute_completion(
        cls,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        response_format: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Executes a chat completion call against Groq API.
        Returns a structured dictionary with execution metadata, tokens, and response text.
        """
        target_model = model or getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile") or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

        if not GROQ_AVAILABLE:
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": 0,
                "model_name": target_model,
                "error_category": "DEPENDENCY_ERROR",
                "error_message": "The official Groq Python SDK is not installed in the environment.",
            }

        if not is_groq_configured():
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": 0,
                "model_name": target_model,
                "error_category": "CONFIG_ERROR",
                "error_message": "Groq API key is not configured. Set GROQ_API_KEY in environment variables.",
            }

        client = get_groq_client()
        if not client:
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": 0,
                "model_name": target_model,
                "error_category": "CLIENT_INIT_ERROR",
                "error_message": "Unable to initialize Groq client.",
            }

        start_time = time.perf_counter()
        try:
            kwargs = {
                "model": target_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format:
                kwargs["response_format"] = response_format

            completion = client.chat.completions.create(**kwargs)
            duration_ms = int((time.perf_counter() - start_time) * 1000)

            choice = completion.choices[0] if completion.choices else None
            content = choice.message.content if choice and choice.message else ""

            # Extract token counts reliably
            usage = getattr(completion, "usage", None)
            tokens_prompt = getattr(usage, "prompt_tokens", 0) if usage else 0
            tokens_completion = getattr(usage, "completion_tokens", 0) if usage else 0
            total_tokens = getattr(usage, "total_tokens", tokens_prompt + tokens_completion) if usage else 0

            return {
                "success": True,
                "content": content,
                "tokens_prompt": tokens_prompt,
                "tokens_completion": tokens_completion,
                "total_tokens": total_tokens,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "",
                "error_message": "",
            }

        except groq.AuthenticationError as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error("Groq Authentication Error: Invalid API key credentials.")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "AUTH_ERROR",
                "error_message": "Authentication failed with Groq AI API. Please verify the API key configuration.",
            }

        except groq.APITimeoutError as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error("Groq API Timeout: Request exceeded timeout threshold.")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "TIMEOUT",
                "error_message": "The AI inference request timed out. Please try again with a narrower scenario scope.",
            }

        except groq.RateLimitError as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.warning("Groq API Rate Limit reached.")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "RATE_LIMIT",
                "error_message": "AI inference rate limit encountered. Please pause for a few seconds before retrying.",
            }

        except groq.APIConnectionError as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error(f"Groq API Connection Error: {str(e)}")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "CONNECTION_ERROR",
                "error_message": "Could not connect to the Groq AI service. Please check network connectivity.",
            }

        except groq.APIStatusError as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.error(f"Groq API Status Error: status_code={e.status_code}")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": f"STATUS_{e.status_code}",
                "error_message": f"AI service returned HTTP {e.status_code}. Please retry your request.",
            }

        except Exception as e:
            duration_ms = int((time.perf_counter() - start_time) * 1000)
            logger.exception("Unexpected exception during Groq AI call.")
            return {
                "success": False,
                "content": "",
                "tokens_prompt": 0,
                "tokens_completion": 0,
                "total_tokens": 0,
                "latency_ms": duration_ms,
                "model_name": target_model,
                "error_category": "SYSTEM_ERROR",
                "error_message": f"An unexpected error occurred while communicating with the AI service: {str(e)}",
            }

