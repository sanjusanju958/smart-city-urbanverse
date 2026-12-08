"""
Management command to seed 4 demo users for UrbanVerse.
One user per role:
- Administrator: admin@urbanverse.local / AdminPass2026!
- Government Planner: planner@urbanverse.local / PlannerPass2026!
- Urban Analyst: analyst@urbanverse.local / AnalystPass2026!
- Public Viewer: viewer@urbanverse.local / ViewerPass2026!
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = "Seeds 4 role-based demo accounts into the UrbanVerse database."

    def handle(self, *args, **options):
        demo_accounts = [
            {
                "username": "admin",
                "email": "admin@urbanverse.local",
                "password": "AdminPass2026!",
                "first_name": "Aiden",
                "last_name": "Administrator",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "username": "planner",
                "email": "planner@urbanverse.local",
                "password": "PlannerPass2026!",
                "first_name": "Patricia",
                "last_name": "Planner",
                "role": User.Role.PLANNER,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "username": "analyst",
                "email": "analyst@urbanverse.local",
                "password": "AnalystPass2026!",
                "first_name": "Anthony",
                "last_name": "Analyst",
                "role": User.Role.ANALYST,
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "username": "viewer",
                "email": "viewer@urbanverse.local",
                "password": "ViewerPass2026!",
                "first_name": "Victoria",
                "last_name": "Viewer",
                "role": User.Role.VIEWER,
                "is_staff": False,
                "is_superuser": False,
            },
        ]

        created_count = 0
        updated_count = 0

        for acc in demo_accounts:
            user = User.objects.filter(email=acc["email"]).first()
            if not user:
                user = User.objects.filter(username=acc["username"]).first()

            if user:
                user.role = acc["role"]
                user.is_staff = acc["is_staff"]
                user.is_superuser = acc["is_superuser"]
                user.first_name = acc["first_name"]
                user.last_name = acc["last_name"]
                user.set_password(acc["password"])
                user.save()
                updated_count += 1
                self.stdout.write(self.style.SUCCESS(f"Updated demo user: {acc['email']} ({acc['role']})"))
            else:
                User.objects.create_user(
                    username=acc["username"],
                    email=acc["email"],
                    password=acc["password"],
                    role=acc["role"],
                    first_name=acc["first_name"],
                    last_name=acc["last_name"],
                    is_staff=acc["is_staff"],
                    is_superuser=acc["is_superuser"],
                )
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"Created demo user: {acc['email']} ({acc['role']})"))

        self.stdout.write(self.style.SUCCESS(f"Done! Created: {created_count}, Updated: {updated_count} demo users."))
