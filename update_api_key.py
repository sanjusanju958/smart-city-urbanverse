#!/usr/bin/env python
"""
UrbanVerse - Quick Groq API Key Configurator (Standalone CLI)
Easily check, validate, and update your Groq API key and model in .env.

Usage:
    python update_api_key.py
    python update_api_key.py --check
    python update_api_key.py gsk_your_key_here
    python update_api_key.py gsk_your_key_here --model llama-3.3-70b-versatile
"""

import sys
import os
import argparse
import getpass
from pathlib import Path

# Add project root to sys.path so we can import key_manager
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

try:
    from ai_engine.services.key_manager import (
        get_current_api_key_info,
        verify_groq_api_key,
        update_env_file,
        mask_key,
        RECOMMENDED_MODELS,
    )
except ImportError:
    # Minimal fallback if called from strange path
    def mask_key(k):
        return ("•" * 28 + k[-4:]) if k and len(k) > 6 else ""

    def get_current_api_key_info():
        k = os.getenv("GROQ_API_KEY", "")
        return {"is_configured": bool(k), "masked_key": mask_key(k), "active_model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")}

    def verify_groq_api_key(k, timeout=5):
        if not k or len(k) < 20 or not k.startswith("gsk_"):
            return False, "Key must start with 'gsk_' and be at least 20 chars.", []
        return True, "Key format is valid.", []

    def update_env_file(new_key=None, new_model=None):
        env_path = BASE_DIR / ".env"
        lines = env_path.read_text().splitlines() if env_path.exists() else []
        new_lines = []
        k_found, m_found = False, False
        for line in lines:
            if new_key and line.strip().startswith("GROQ_API_KEY="):
                new_lines.append(f"GROQ_API_KEY={new_key}")
                k_found = True
            elif new_model and line.strip().startswith("GROQ_MODEL="):
                new_lines.append(f"GROQ_MODEL={new_model}")
                m_found = True
            else:
                new_lines.append(line)
        if new_key and not k_found:
            new_lines.append(f"GROQ_API_KEY={new_key}")
        if new_model and not m_found:
            new_lines.append(f"GROQ_MODEL={new_model}")
        env_path.write_text("\n".join(new_lines) + "\n")
        return True, "Saved"


def main():
    parser = argparse.ArgumentParser(
        description="UrbanVerse - Easily update or change your Groq API key and model."
    )
    parser.add_argument(
        "api_key",
        nargs="?",
        type=str,
        default=None,
        help="New Groq API key (starts with 'gsk_'). If omitted, you will be prompted securely.",
    )
    parser.add_argument(
        "--check",
        "-c",
        action="store_true",
        help="Check the status of the currently configured key and test connectivity.",
    )
    parser.add_argument(
        "--model",
        "-m",
        type=str,
        default=None,
        help="Groq LLM model name (e.g. llama-3.3-70b-versatile, llama-3.1-8b-instant).",
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip verification with Groq Cloud.",
    )

    args = parser.parse_args()

    print("\n=======================================================")
    print("  UrbanVerse Smart City — Groq API Key Configuration")
    print("=======================================================")

    info = get_current_api_key_info()

    if args.check:
        print("\n[Status Report]")
        if info["is_configured"]:
            print(f"  • Current Status: Configured")
            print(f"  • Masked Key:     {info['masked_key']}")
            print(f"  • Active Model:   {info['active_model']}")
            print("\nTesting connectivity with Groq Cloud...")
            is_valid, msg, models = verify_groq_api_key(info.get("raw_key", ""))
            if is_valid:
                print(f"  ✓ {msg}")
                if models:
                    print(f"  ✓ Found {len(models)} models available on your account.")
            else:
                print(f"  ✗ {msg}")
        else:
            print("  • Current Status: NOT configured (empty or placeholder)")
            print("  Run 'python update_api_key.py' to configure your key.")
        print("\n=======================================================\n")
        return

    new_key = args.api_key
    if not new_key:
        if info["is_configured"]:
            print(f"  Current Key:   {info['masked_key']}")
            print(f"  Current Model: {info['active_model']}\n")
        else:
            print("  No API key configured currently.\n")

        print("Get your free Groq API key here: https://console.groq.com/keys")
        try:
            prompt_input = getpass.getpass("  Enter new Groq API Key (starts with gsk_): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nAborted.")
            return

        if not prompt_input:
            print("  Operation cancelled. No changes were made.\n")
            return
        new_key = prompt_input

    # Model choice
    new_model = args.model
    if not new_model and not args.api_key:
        print("\nSelect Groq Model (or press Enter to keep current):")
        models_list = [
            ("1", "llama-3.3-70b-versatile", "Llama 3.3 70B (Recommended - Master planning)"),
            ("2", "llama-3.1-8b-instant", "Llama 3.1 8B Instant (Ultra-fast, low latency)"),
            ("3", "mixtral-8x7b-32768", "Mixtral 8x7B (32k context, spatial analysis)"),
            ("4", "qwen-qwq-32b", "Qwen QwQ 32B (Analytical reasoning)"),
        ]
        for num, mid, desc in models_list:
            mark = " [CURRENT]" if mid == info["active_model"] else ""
            print(f"   [{num}] {desc}{mark}")
        try:
            choice = input("Enter choice [1-4] or press Enter to keep current: ").strip()
            choice_map = {m[0]: m[1] for m in models_list}
            if choice in choice_map:
                new_model = choice_map[choice]
        except (KeyboardInterrupt, EOFError):
            pass

    # Verify
    if not args.no_verify:
        print("\nVerifying key with Groq Cloud...")
        is_valid, msg, models = verify_groq_api_key(new_key)
        if not is_valid:
            print(f"  ✗ Verification failed: {msg}")
            print("  Key was NOT saved. Pass --no-verify if you wish to override.\n")
            return
        print(f"  ✓ {msg}")

    # Save
    success, save_msg = update_env_file(new_key=new_key, new_model=new_model)
    if success:
        print(f"\n  ✓ Successfully updated .env file!")
        print(f"  • Masked Key:   {mask_key(new_key)}")
        if new_model:
            print(f"  • Active Model: {new_model}")
        print("\nAll UrbanVerse AI planning and analytics features can now use this key.")
    else:
        print(f"\n  ✗ Error saving: {save_msg}")

    print("=======================================================\n")


if __name__ == "__main__":
    main()
