"""
UrbanVerse - Groq API Key & Model Configuration Manager
Provides utilities to inspect, validate, live-test, and update Groq API keys and models
across .env files and runtime Django/os environments safely and reliably.
"""

import os
import re
import logging
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

logger = logging.getLogger("ai_engine")

RECOMMENDED_MODELS = [
    {
        "id": "llama-3.3-70b-versatile",
        "name": "Llama 3.3 70B Versatile",
        "badge": "Recommended",
        "description": "High reasoning capability, 128k context window, ideal for municipal master planning.",
    },
    {
        "id": "llama-3.1-8b-instant",
        "name": "Llama 3.1 8B Instant",
        "badge": "Fastest",
        "description": "Sub-second latency, lightweight summaries, and real-time validations.",
    },
    {
        "id": "mixtral-8x7b-32768",
        "name": "Mixtral 8x7B 32k",
        "badge": "Balanced",
        "description": "Mixture of experts model with 32k context window for spatial analytics.",
    },
    {
        "id": "qwen-qwq-32b",
        "name": "Qwen QwQ 32B",
        "badge": "Reasoning",
        "description": "Advanced analytical and quantitative planning diagnostics.",
    },
]


def get_env_file_path() -> Path:
    """
    Locates the .env file in the Django project base directory or current directory.
    """
    try:
        from django.conf import settings
        if hasattr(settings, "BASE_DIR"):
            return Path(settings.BASE_DIR) / ".env"
    except Exception:
        pass

    # Fallback to search from current working directory
    cwd = Path.cwd()
    if (cwd / ".env").exists():
        return cwd / ".env"
    if (cwd / "Urbanverse" / ".env").exists():
        return cwd / "Urbanverse" / ".env"
    return cwd / ".env"


def mask_key(api_key: Optional[str]) -> str:
    """
    Safely masks an API key, showing only the last 4 characters.
    Never exposes the prefix or raw key characters to prevent leakage in UI or logs.
    """
    if not api_key:
        return ""
    key = str(api_key).strip()
    if len(key) <= 6:
        return "••••••••"
    # Return masked bullet characters followed by last 4 chars (e.g. ••••••••••••••••qV5h)
    return "•" * 28 + key[-4:]


def read_env_values() -> Dict[str, str]:
    """
    Parses key-value pairs directly from .env file without requiring dotenv.
    """
    env_path = get_env_file_path()
    values = {}
    if env_path.exists():
        try:
            content = env_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = env_path.read_text(encoding="latin-1")
        for line in content.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip("'\"")
    return values


def get_current_api_key_info() -> Dict[str, Any]:
    """
    Retrieves current Groq API key configuration status, masked representation,
    and active model without leaking the raw key in templates.
    """
    env_vals = read_env_values()
    raw_key = os.getenv("GROQ_API_KEY") or env_vals.get("GROQ_API_KEY", "")
    active_model = os.getenv("GROQ_MODEL") or env_vals.get("GROQ_MODEL", "llama-3.3-70b-versatile")

    try:
        from django.conf import settings
        raw_key = getattr(settings, "GROQ_API_KEY", raw_key)
        active_model = getattr(settings, "GROQ_MODEL", active_model)
    except Exception:
        pass

    raw_key = str(raw_key or "").strip()
    is_configured = bool(raw_key and not raw_key.startswith("your_") and len(raw_key) > 10)

    return {
        "raw_key": raw_key if is_configured else "",
        "is_configured": is_configured,
        "masked_key": mask_key(raw_key) if is_configured else "",
        "active_model": active_model,
        "recommended_models": RECOMMENDED_MODELS,
    }


def verify_groq_api_key(api_key: str, timeout: int = 6) -> Tuple[bool, str, List[str]]:
    """
    Validates the format and optionally performs a live network probe against Groq Cloud.
    Returns (is_valid, message, available_models_list).
    """
    key = str(api_key or "").strip()

    # 1. Format validation
    if not key:
        return False, "API key cannot be blank.", []
    if key.startswith("your_") or "placeholder" in key.lower():
        return False, "The provided string appears to be a placeholder, not a valid Groq API key.", []
    if len(key) < 20:
        return False, "API key is too short. Groq API keys are typically ~56 characters long.", []
    if not key.startswith("gsk_"):
        return False, "Invalid key format. Groq API keys must begin with the prefix 'gsk_'.", []

    # 2. Live network probe via Groq SDK
    try:
        from groq import Groq, AuthenticationError, PermissionDeniedError, APITimeoutError, APIConnectionError
        client = Groq(api_key=key, timeout=timeout)
        models_resp = client.models.list()
        model_ids = [m.id for m in models_resp.data] if hasattr(models_resp, "data") else []
        return True, "API Key successfully verified on Groq Cloud! Connection active.", model_ids

    except AuthenticationError:
        return False, "Authentication failed (HTTP 401): Groq Cloud rejected this key. Please verify your key at console.groq.com.", []
    except PermissionDeniedError:
        return False, "Permission denied (HTTP 403): This API key does not have access permissions.", []
    except (APIConnectionError, APITimeoutError) as e:
        logger.warning(f"Groq network probe encountered connection constraint: {e}")
        return True, "Key format is valid (gsk_...). Note: Network probe timed out or is offline; key can still be applied.", []
    except ImportError:
        return True, "Key format is valid (gsk_...). Note: groq package not imported; live test skipped.", []
    except Exception as e:
        logger.warning(f"Groq verification non-fatal notice: {e}")
        return True, f"Key format is valid. (Verification note: {str(e)})", []


def update_env_file(
    new_key: Optional[str] = None,
    new_model: Optional[str] = None,
    env_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    """
    Safely writes new GROQ_API_KEY and/or GROQ_MODEL to the .env file,
    preserving comments, blank lines, and other variables.
    Also synchronizes runtime os.environ and django.conf.settings.
    """
    target_path = env_path or get_env_file_path()

    # Ensure target .env exists; if not, create or copy from .env.example
    if not target_path.exists():
        example_path = target_path.parent / ".env.example"
        if example_path.exists():
            try:
                target_path.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8")
            except Exception:
                target_path.touch()
        else:
            target_path.touch()

    try:
        content = target_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = target_path.read_text(encoding="latin-1")

    lines = content.splitlines()

    key_found = False
    model_found = False
    new_lines = []

    clean_key = new_key.strip() if new_key else None
    clean_model = new_model.strip() if new_model else None

    for line in lines:
        stripped = line.strip()
        if clean_key is not None and (stripped.startswith("GROQ_API_KEY=") or stripped.startswith("GROQ_API_KEY =")):
            new_lines.append(f"GROQ_API_KEY={clean_key}")
            key_found = True
        elif clean_model is not None and (stripped.startswith("GROQ_MODEL=") or stripped.startswith("GROQ_MODEL =")):
            new_lines.append(f"GROQ_MODEL={clean_model}")
            model_found = True
        else:
            new_lines.append(line)

    if clean_key is not None and not key_found:
        new_lines.append(f"GROQ_API_KEY={clean_key}")

    if clean_model is not None and not model_found:
        new_lines.append(f"GROQ_MODEL={clean_model}")

    # Write back
    updated_content = "\n".join(new_lines) + "\n"
    target_path.write_text(updated_content, encoding="utf-8")

    # Update runtime environment
    if clean_key is not None:
        os.environ["GROQ_API_KEY"] = clean_key
    if clean_model is not None:
        os.environ["GROQ_MODEL"] = clean_model

    # Synchronize Django settings if loaded
    try:
        from django.conf import settings
        if clean_key is not None and hasattr(settings, "GROQ_API_KEY"):
            settings.GROQ_API_KEY = clean_key
        if clean_model is not None and hasattr(settings, "GROQ_MODEL"):
            settings.GROQ_MODEL = clean_model
    except Exception:
        pass

    return True, "Environment and runtime successfully updated."
