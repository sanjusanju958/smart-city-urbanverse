"""
UrbanVerse - Update Groq API Key Management Command
Allows checking, testing, and updating the Groq Generative AI API key and model
from the command line with interactive prompts or direct arguments.

Usage:
    python manage.py update_api_key --check
    python manage.py update_api_key gsk_your_new_key_here
    python manage.py update_api_key gsk_your_new_key_here --model llama-3.3-70b-versatile
    python manage.py update_api_key  (interactive mode)
"""

import getpass
from django.core.management.base import BaseCommand
from ai_engine.services.key_manager import (
    get_current_api_key_info,
    verify_groq_api_key,
    update_env_file,
    RECOMMENDED_MODELS,
    mask_key,
)


class Command(BaseCommand):
    help = "Inspects, tests, and updates the Groq API key and model for UrbanVerse."

    def add_arguments(self, parser):
        parser.add_argument(
            "api_key",
            nargs="?",
            type=str,
            default=None,
            help="New Groq API key (starts with 'gsk_'). If omitted, you will be prompted securely.",
        )
        parser.add_argument(
            "--check",
            action="store_true",
            help="Check and test the currently active API key without modifying it.",
        )
        parser.add_argument(
            "--model",
            type=str,
            default=None,
            help="Groq LLM model name (e.g. llama-3.3-70b-versatile, llama-3.1-8b-instant).",
        )
        parser.add_argument(
            "--no-verify",
            action="store_true",
            help="Skip live network verification with Groq Cloud.",
        )

    def handle(self, *args, **options):
        # 1. Check mode
        if options["check"]:
            self.stdout.write(self.style.NOTICE("Checking current Groq API key configuration..."))
            info = get_current_api_key_info()
            if not info["is_configured"]:
                self.stdout.write(self.style.WARNING("No valid Groq API key is currently configured."))
                self.stdout.write(self.style.NOTICE("Run 'python manage.py update_api_key' to configure one."))
                return

            self.stdout.write(f"  • Masked Key:   {info['masked_key']}")
            self.stdout.write(f"  • Active Model: {info['active_model']}")

            self.stdout.write("Testing connectivity with Groq Cloud...")
            is_valid, msg, models = verify_groq_api_key(info.get("raw_key", ""))
            if is_valid:
                self.stdout.write(self.style.SUCCESS(f"✓ {msg}"))
                if models:
                    self.stdout.write(self.style.NOTICE(f"  Accessible models: {len(models)} found on Groq."))
            else:
                self.stdout.write(self.style.ERROR(f"✗ Verification failed: {msg}"))
            return

        # 2. Get API key from argument or interactive input
        new_key = options["api_key"]
        if not new_key:
            info = get_current_api_key_info()
            self.stdout.write(self.style.NOTICE("\n--- UrbanVerse Groq API Key Setup ---"))
            if info["is_configured"]:
                self.stdout.write(f"Current key:   {info['masked_key']}")
                self.stdout.write(f"Current model: {info['active_model']}\n")
            else:
                self.stdout.write("No API key currently configured.\n")

            self.stdout.write("You can obtain a free key at: https://console.groq.com/keys\n")
            prompt_input = getpass.getpass("Enter new Groq API Key (starts with gsk_): ").strip()
            if not prompt_input:
                self.stdout.write(self.style.WARNING("Operation cancelled. Key was not changed."))
                return
            new_key = prompt_input

        # 3. Handle model selection
        new_model = options.get("model")

        # 4. Verification
        if not options["no_verify"]:
            self.stdout.write("Verifying API key format and connectivity...")
            is_valid, msg, models = verify_groq_api_key(new_key)
            if not is_valid:
                self.stdout.write(self.style.ERROR(f"✗ Error: {msg}"))
                self.stdout.write(self.style.WARNING("Key was not saved. Use --no-verify to force save."))
                return
            self.stdout.write(self.style.SUCCESS(f"✓ {msg}"))

        # 5. Save to .env and runtime
        success, save_msg = update_env_file(new_key=new_key, new_model=new_model)
        if success:
            masked = mask_key(new_key)
            self.stdout.write(self.style.SUCCESS(f"\n✓ Successfully updated Groq API Key in .env and runtime!"))
            self.stdout.write(f"  • Masked Key:   {masked}")
            if new_model:
                self.stdout.write(f"  • Model Set:    {new_model}")
            self.stdout.write(self.style.NOTICE("AI Engine components can now use this key immediately.\n"))
        else:
            self.stdout.write(self.style.ERROR(f"Failed to update .env: {save_msg}"))
