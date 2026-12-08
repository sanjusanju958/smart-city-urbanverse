"""
UrbanVerse - Automated Unit Tests for API Key Management & Updating
Tests verify key masking, validation, .env writing, management commands,
and admin UI views for updating the Groq API key and model.
"""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from ai_engine.services.key_manager import (
    mask_key,
    verify_groq_api_key,
    update_env_file,
    get_current_api_key_info,
)


class KeyManagerServiceTests(TestCase):
    """
    Tests for core key manager helper functions.
    """

    def test_mask_key_security(self):
        # Empty key
        self.assertEqual(mask_key(""), "")
        self.assertEqual(mask_key(None), "")

        # Short key
        self.assertEqual(mask_key("12345"), "••••••••")

        # Typical Groq key
        full_key = "gsk_test1234567890abcdefghijklmnopqrstuvwxyz9999"
        masked = mask_key(full_key)
        self.assertTrue(masked.endswith("9999"))
        self.assertNotIn("gsk_", masked, "Masked key must never contain gsk_ prefix to prevent UI leakage")

    def test_verify_groq_api_key_formatting(self):
        # Blank
        valid, msg, _ = verify_groq_api_key("")
        self.assertFalse(valid)
        self.assertIn("cannot be blank", msg.lower())

        # Placeholder
        valid, msg, _ = verify_groq_api_key("your_groq_api_key_here")
        self.assertFalse(valid)
        self.assertIn("placeholder", msg.lower())

        # Too short
        valid, msg, _ = verify_groq_api_key("gsk_short")
        self.assertFalse(valid)
        self.assertIn("too short", msg.lower())

        # Missing prefix
        valid, msg, _ = verify_groq_api_key("invalidprefix12345678901234567890")
        self.assertFalse(valid)
        self.assertIn("gsk_", msg)

    def test_update_env_file_preserves_content(self):
        with TemporaryDirectory() as tmpdir:
            test_env = Path(tmpdir) / ".env"
            test_env.write_text(
                "# Header comment\n"
                "DEBUG=True\n"
                "GROQ_API_KEY=gsk_oldkey12345678901234567890\n"
                "GROQ_MODEL=llama-3.1-8b-instant\n"
                "# Footer comment\n",
                encoding="utf-8",
            )

            success, msg = update_env_file(
                new_key="gsk_newkey99999999999999999999",
                new_model="llama-3.3-70b-versatile",
                env_path=test_env,
            )

            self.assertTrue(success)
            content = test_env.read_text(encoding="utf-8")
            self.assertIn("GROQ_API_KEY=gsk_newkey99999999999999999999", content)
            self.assertIn("GROQ_MODEL=llama-3.3-70b-versatile", content)
            self.assertIn("# Header comment", content)
            self.assertIn("DEBUG=True", content)
            self.assertIn("# Footer comment", content)


class AdminAPIKeyViewsTests(TestCase):
    """
    Tests for admin update and test endpoints.
    """

    def setUp(self):
        self.password = "AdminTest2026!"
        self.admin = User.objects.create_user(
            username="key_admin",
            email="admin@urbanverse.test",
            password=self.password,
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        self.planner = User.objects.create_user(
            username="key_planner",
            email="planner@urbanverse.test",
            password=self.password,
            role=User.Role.PLANNER,
        )

    def test_non_admin_cannot_update_key(self):
        self.client.login(username="key_planner", password=self.password)
        resp = self.client.post(
            reverse("ai_engine:admin_update_api_key"),
            {"api_key": "gsk_newkey12345678901234567890"},
        )
        # Denied with HTTP 403 by @admin_required
        self.assertEqual(resp.status_code, 403)

    @patch("ai_engine.views.update_env_file", return_value=(True, "Success"))
    @patch("ai_engine.views.verify_groq_api_key", return_value=(True, "Valid key", []))
    def test_admin_can_update_key(self, mock_verify, mock_update):
        self.client.login(username="key_admin", password=self.password)
        resp = self.client.post(
            reverse("ai_engine:admin_update_api_key"),
            {
                "api_key": "gsk_newkey12345678901234567890",
                "model": "llama-3.3-70b-versatile",
                "verify_live": "on",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        mock_verify.assert_called_once()
        mock_update.assert_called_once()

    @patch("ai_engine.views.verify_groq_api_key", return_value=(True, "Live test passed", ["llama-3.3-70b-versatile"]))
    def test_admin_can_test_api_key_ajax(self, mock_verify):
        self.client.login(username="key_admin", password=self.password)
        resp = self.client.post(
            reverse("ai_engine:admin_test_api_key"),
            {"api_key": "gsk_test12345678901234567890"},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["message"], "Live test passed")
