"""
UrbanVerse - Alias Command for update_api_key
Provides 'python manage.py set_api_key' as an alternative command name.
"""

from ai_engine.management.commands.update_api_key import Command as UpdateCommand


class Command(UpdateCommand):
    help = "Sets or updates the Groq API key and model for UrbanVerse (alias for update_api_key)."

