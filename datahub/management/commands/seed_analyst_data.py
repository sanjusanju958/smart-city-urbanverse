"""
UrbanVerse - Seed Analyst Workspace Command
Seeds comprehensive smart city datasets, automated validations, analytics runs, and AI insights.

Usage:
    python manage.py seed_analyst_data
    python manage.py seed_analyst_data --clear
"""

from django.core.management.base import BaseCommand
from datahub.seed import seed_analyst_mock_data


class Command(BaseCommand):
    help = "Seeds comprehensive municipal civic datasets, validations, analytics runs, and AI insights for the Urban Analyst workspace."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing datasets, validations, analytics runs, and insights before seeding.",
        )

    def handle(self, *args, **options):
        clear_existing = options.get("clear", False)
        self.stdout.write(self.style.NOTICE("Seeding Urban Analyst datasets and telemetry..."))

        result = seed_analyst_mock_data(clear_existing=clear_existing)

        self.stdout.write(self.style.SUCCESS(
            f"✓ Successfully seeded {result['datasets_count']} civic datasets across transit, air quality, solar, water, waste, and population.\n"
            f"✓ Generated {result['validations_count']} automated quality validation reports.\n"
            f"✓ Computed {result['analytics_count']} multi-domain urban analytics model runs.\n"
            f"✓ Synthesized {result['insights_count']} AI data insights & policy recommendations."
        ))

