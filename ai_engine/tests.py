"""
UrbanVerse - AI Engine Automated Test Suite
Phase 8: Comprehensive Generative AI Integration using Groq SDK.
Tests cover GroqClientService, AIPromptBuilder, AIResponseParser, AIOrchestrator,
Role-Based Access Control, Telemetry, and Mocked API Scenarios.
"""

import json
from unittest.mock import MagicMock, patch
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import User
from ai_engine.models import AIInteraction
from ai_engine.services.groq_client import GroqClientService, get_groq_client, is_groq_configured
from ai_engine.services.prompt_builder import AIPromptBuilder
from ai_engine.services.response_parser import AIResponseParser

PLANNER_REQUIRED_SECTIONS = AIResponseParser.REQUIRED_PLANNER_SECTIONS
from ai_engine.services.ai_orchestrator import AIOrchestrator
from core.models import City
from datahub.models import Dataset
from analytics.models import DataInsight


class GroqClientServiceTests(TestCase):
    """
    Unit tests for GroqClientService client wrapper and resilience.
    """

    def test_is_groq_configured_checks_api_key(self):
        with override_settings(GROQ_API_KEY="gsk_mock_valid_key_1234567890abcdef"):
            self.assertTrue(is_groq_configured())

        with override_settings(GROQ_API_KEY=""):
            self.assertFalse(is_groq_configured())

        with override_settings(GROQ_API_KEY="your_groq_api_key_here"):
            self.assertFalse(is_groq_configured())

    def test_unconfigured_execute_completion(self):
        with override_settings(GROQ_API_KEY=""):
            result = GroqClientService.execute_completion(
                messages=[{"role": "user", "content": "Hello"}]
            )
            self.assertFalse(result["success"])
            self.assertEqual(result["error_category"], "CONFIG_ERROR")
            self.assertIn("not configured", result["error_message"])

    @patch("ai_engine.services.groq_client.is_groq_configured", return_value=True)
    @patch("ai_engine.services.groq_client.get_groq_client")
    def test_successful_mocked_completion(self, mock_get_client, mock_is_configured):
        mock_client = MagicMock()
        mock_choice = MagicMock()
        mock_choice.message.content = '{"executive_summary": "Test summary"}'
        mock_usage = MagicMock()
        mock_usage.prompt_tokens = 120
        mock_usage.completion_tokens = 60
        mock_usage.total_tokens = 180

        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        mock_response.usage = mock_usage
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client

        result = GroqClientService.execute_completion(
            messages=[{"role": "user", "content": "Hello"}]
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], '{"executive_summary": "Test summary"}')
        self.assertEqual(result["tokens_prompt"], 120)
        self.assertEqual(result["tokens_completion"], 60)
        self.assertEqual(result["total_tokens"], 180)
        self.assertGreaterEqual(result["latency_ms"], 0)
        self.assertEqual(result["error_category"], "")

    @patch("ai_engine.services.groq_client.is_groq_configured", return_value=True)
    @patch("ai_engine.services.groq_client.get_groq_client")
    def test_timeout_handling(self, mock_get_client, mock_is_configured):
        import groq
        mock_client = MagicMock()
        mock_request = MagicMock()
        mock_client.chat.completions.create.side_effect = groq.APITimeoutError(request=mock_request)
        mock_get_client.return_value = mock_client

        result = GroqClientService.execute_completion(
            messages=[{"role": "user", "content": "Hello"}]
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error_category"], "TIMEOUT")
        self.assertIn("timed out", result["error_message"].lower())

    @patch("ai_engine.services.groq_client.is_groq_configured", return_value=True)
    @patch("ai_engine.services.groq_client.get_groq_client")
    def test_rate_limit_handling(self, mock_get_client, mock_is_configured):
        import groq
        mock_client = MagicMock()
        mock_response = MagicMock(status_code=429)
        mock_client.chat.completions.create.side_effect = groq.RateLimitError(
            message="Rate limit exceeded",
            response=mock_response,
            body={"error": {"message": "Rate limit exceeded"}},
        )
        mock_get_client.return_value = mock_client

        result = GroqClientService.execute_completion(
            messages=[{"role": "user", "content": "Hello"}]
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error_category"], "RATE_LIMIT")
        self.assertIn("rate limit", result["error_message"].lower())

    @patch("ai_engine.services.groq_client.is_groq_configured", return_value=True)
    @patch("ai_engine.services.groq_client.get_groq_client")
    def test_auth_error_handling(self, mock_get_client, mock_is_configured):
        import groq
        mock_client = MagicMock()
        mock_response = MagicMock(status_code=401)
        mock_client.chat.completions.create.side_effect = groq.AuthenticationError(
            message="Invalid API Key",
            response=mock_response,
            body={"error": {"message": "Invalid API Key"}},
        )
        mock_get_client.return_value = mock_client

        result = GroqClientService.execute_completion(
            messages=[{"role": "user", "content": "Hello"}]
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["error_category"], "AUTH_ERROR")
        self.assertIn("Authentication failed", result["error_message"])


class AIPromptBuilderTests(TestCase):
    """
    Unit tests for AIPromptBuilder input sanitization, length capping, and prompt construction.
    """

    def test_input_sanitization_removes_xss_and_control_chars(self):
        malicious = "<script>alert('xss')</script>\x00\x08<b>Zoning Plan</b>"
        cleaned = AIPromptBuilder.sanitize_input(malicious)
        self.assertNotIn("<script>", cleaned)
        self.assertNotIn("\x00", cleaned)
        self.assertEqual(cleaned, "alert('xss')Zoning Plan")

    def test_length_capping(self):
        long_text = "A" * 5000
        cleaned = AIPromptBuilder.sanitize_input(long_text, max_len=1500)
        self.assertTrue(cleaned.startswith("A" * 1500))
        self.assertTrue(cleaned.endswith("..."))
        self.assertEqual(len(cleaned), 1503)

    def test_planner_proposal_prompt_demands_10_sections(self):
        messages = AIPromptBuilder.build_planner_proposal_prompt(
            municipality="Metro City",
            category="TRANSPORTATION",
            title="Corridor Upgrade",
            problem_statement="Traffic bottlenecks",
        )
        self.assertEqual(len(messages), 2)
        system_content = messages[0]["content"]
        for sec in PLANNER_REQUIRED_SECTIONS:
            self.assertIn(sec, system_content)
        self.assertIn("JSON", system_content)

    def test_analyst_system_prompt_enforces_aggregate_safety(self):
        messages = AIPromptBuilder.build_analyst_insights_prompt(
            dataset_title="Transit Metrics",
            category="TRANSPORTATION",
            city_name="Metro City",
            row_count=5000,
            column_count=8,
            columns_schema={"corridor": "string", "speed": "float"},
        )
        self.assertEqual(len(messages), 2)
        system_content = messages[0]["content"]
        self.assertIn("NEVER invent numbers", system_content)
        self.assertIn("correlation does not prove causation", system_content)
        user_content = messages[1]["content"]
        self.assertIn("Dimensions: 5000 rows, 8 columns", user_content)


class AIResponseParserTests(TestCase):
    """
    Unit tests for AIResponseParser JSON parsing, markdown fence removal, and schema repair.
    """

    def test_parse_valid_json(self):
        sample = {sec: f"Content for {sec}" for sec in PLANNER_REQUIRED_SECTIONS}
        raw_text = json.dumps(sample)
        extracted = AIResponseParser.extract_json(raw_text)
        self.assertIsInstance(extracted, dict)
        parsed = AIResponseParser.parse_planner_proposal(raw_text)
        self.assertEqual(parsed["executive_summary"], "Content for executive_summary")

    def test_parse_markdown_fenced_json(self):
        sample = {sec: f"Section {sec}" for sec in PLANNER_REQUIRED_SECTIONS}
        raw_text = f"```json\n{json.dumps(sample)}\n```"
        extracted = AIResponseParser.extract_json(raw_text)
        self.assertIsInstance(extracted, dict)
        parsed = AIResponseParser.parse_planner_proposal(raw_text)
        self.assertEqual(parsed["recommended_next_steps"], "Section recommended_next_steps")

    def test_parse_partial_json_fills_missing_keys(self):
        partial = {
            "executive_summary": "Only summary present",
            "existing_problem": "Traffic congestion",
        }
        raw_text = json.dumps(partial)
        parsed = AIResponseParser.parse_planner_proposal(raw_text)
        for sec in PLANNER_REQUIRED_SECTIONS:
            self.assertIn(sec, parsed)
            self.assertTrue(len(parsed[sec]) > 0)

    def test_fallback_on_completely_invalid_json(self):
        garbage = "This is not JSON at all, it's just raw prose explanation from the LLM."
        fallback_ctx = {
            "title": "Green Belt Expansion",
            "problem": "Insufficient tree cover",
            "strategies": "Plant 10,000 indigenous trees",
            "municipality": "Garden City",
            "category": "ENVIRONMENT",
        }
        parsed = AIResponseParser.parse_planner_proposal(garbage, fallback_context=fallback_ctx)
        self.assertIn("executive_summary", parsed)
        for sec in PLANNER_REQUIRED_SECTIONS:
            self.assertIn(sec, parsed)
            self.assertTrue(len(parsed[sec]) > 0)


class AIOrchestratorTests(TestCase):
    """
    Integration tests for AIOrchestrator coordination and telemetry logging.
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username="orchestrator_planner",
            email="orch@urbanverse.local",
            password="SecurePass2026!",
            role=User.Role.PLANNER,
        )
        self.city = City.objects.create(
            name="Metro City",
            state="State",
            country="Country",
            geographic_area=150.50,
        )

    @patch("ai_engine.services.ai_orchestrator.is_groq_configured", return_value=True)
    @patch("ai_engine.services.ai_orchestrator.GroqClientService.execute_completion")
    def test_orchestrate_planner_proposal_success(self, mock_execute, mock_is_configured):
        mock_execute.return_value = {
            "success": True,
            "content": json.dumps({sec: f"Synthesized {sec}" for sec in PLANNER_REQUIRED_SECTIONS}),
            "tokens_prompt": 450,
            "tokens_completion": 300,
            "total_tokens": 750,
            "latency_ms": 520,
            "model_name": "llama-3.3-70b-versatile",
            "error_category": "",
            "error_message": "",
        }

        result = AIOrchestrator.orchestrate_planner_proposal(
            user=self.user,
            municipality="Metro City",
            category="TRANSPORTATION",
            title="Corridor Modernization",
            problem_statement="Severe congestion at peak hours",
            strategies="Dedicated bus rapid transit lanes",
            capability="Development Proposal Drafting",
        )

        self.assertTrue(result["success"])
        self.assertIn("proposal", result)
        self.assertEqual(result["proposal"]["executive_summary"], "Synthesized executive_summary")

        # Telemetry verification
        log = AIInteraction.objects.filter(user=self.user).latest("created_at")
        self.assertEqual(log.status, AIInteraction.Status.SUCCESS)
        self.assertEqual(log.total_tokens, 750)
        self.assertEqual(log.user_role, "PLANNER")

    @patch("ai_engine.services.ai_orchestrator.is_groq_configured", return_value=True)
    @patch("ai_engine.services.ai_orchestrator.GroqClientService.execute_completion")
    def test_orchestrate_planner_proposal_fallback_on_api_error(self, mock_execute, mock_is_configured):
        mock_execute.return_value = {
            "success": False,
            "content": "",
            "tokens_prompt": 0,
            "tokens_completion": 0,
            "total_tokens": 0,
            "latency_ms": 30000,
            "model_name": "llama-3.3-70b-versatile",
            "error_category": "TIMEOUT",
            "error_message": "Request to Groq timed out after 30 seconds",
        }

        result = AIOrchestrator.orchestrate_planner_proposal(
            user=self.user,
            municipality="Metro City",
            category="ENVIRONMENT",
            title="Park Revitalization",
            problem_statement="Degraded urban wetlands",
            strategies="Ecological restoration and boardwalks",
        )

        self.assertTrue(result["success"])
        self.assertIn("Fallback proposal provided", result["warning"])
        self.assertIn("Park Revitalization", result["proposal"]["proposed_solution"])

        # Telemetry should record the timeout failure
        log = AIInteraction.objects.filter(user=self.user).latest("created_at")
        self.assertEqual(log.status, AIInteraction.Status.FAILED)
        self.assertEqual(log.error_category, "TIMEOUT")


class AIMonitoringViewTests(TestCase):
    """
    Tests for Admin AI telemetry, breakdowns, and monitoring dashboard.
    """

    def setUp(self):
        self.password = "AdminAIMonitor2026!"
        self.admin = User.objects.create_superuser(
            username="ai_admin",
            email="ai_admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="ai_planner",
            email="ai_planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )

        AIInteraction.objects.create(
            user=self.admin,
            user_role="ADMIN",
            module="AI Planning Assistant",
            request_category="PLANNER_PROPOSAL",
            model_name="llama-3.3-70b-versatile",
            tokens_prompt=500,
            tokens_completion=250,
            total_tokens=750,
            response_time_ms=420,
            status=AIInteraction.Status.SUCCESS,
            prompt_preview="Generate zoning density recommendations for ward 12",
        )
        AIInteraction.objects.create(
            user=self.planner,
            user_role="PLANNER",
            module="Urban Analytics",
            request_category="ANALYST_INSIGHT",
            model_name="mixtral-8x7b-32768",
            tokens_prompt=300,
            tokens_completion=100,
            total_tokens=400,
            response_time_ms=280,
            status=AIInteraction.Status.FAILED,
            error_category="RATE_LIMIT",
            error_message="Context length budget exceeded",
            prompt_preview="Forecast traffic congestion along West Corridor",
        )

    def test_non_admin_cannot_access_ai_monitoring(self):
        self.client.login(username="ai_planner", password=self.password)
        response = self.client.get(reverse("ai_engine:admin_monitoring"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_ai_monitoring_and_views_aggregates(self):
        self.client.login(username="ai_admin", password=self.password)
        response = self.client.get(reverse("ai_engine:admin_monitoring"))
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["total_requests"], 2)
        self.assertEqual(response.context["success_rate"], 50.0)
        self.assertEqual(response.context["failure_rate"], 50.0)
        self.assertEqual(response.context["total_tokens"], 1150)
        self.assertEqual(response.context["avg_latency"], 350.0)

        self.assertContains(response, "llama-3.3-70b-versatile")
        self.assertContains(response, "mixtral-8x7b-32768")
        self.assertContains(response, "AI Model Monitoring")
        self.assertContains(response, "Requests by Subsystem Module")
        self.assertContains(response, "Requests by User Role")

    def test_admin_filters_ai_telemetry_logs(self):
        self.client.login(username="ai_admin", password=self.password)

        response = self.client.get(reverse("ai_engine:admin_monitoring"), {"status": "FAILED"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Urban Analytics")
        self.assertNotContains(response, "Generate zoning density")

        response_search = self.client.get(reverse("ai_engine:admin_monitoring"), {"q": "zoning"})
        self.assertEqual(response_search.status_code, 200)
        self.assertContains(response_search, "AI Planning Assistant")
        self.assertNotContains(response_search, "Forecast traffic congestion")

    def test_zero_api_key_leakage_in_monitoring(self):
        self.client.login(username="ai_admin", password=self.password)
        response = self.client.get(reverse("ai_engine:admin_monitoring"))
        self.assertNotContains(response, "gsk_")


class PlannerAIAssistantViewTests(TestCase):
    """
    Automated tests for AI Planning Assistant UI and AJAX proposal generation.
    """

    def setUp(self):
        self.password = "AIAssistantSecure1!"
        self.planner = User.objects.create_user(
            username="workbench_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="workbench_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )
        self.city = City.objects.create(
            name="Smart City",
            state="State",
            country="Country",
            geographic_area=120.00,
        )

    def test_planner_accesses_ai_assistant_workbench(self):
        self.client.login(username="workbench_planner", password=self.password)
        response = self.client.get(reverse("ai_engine:planner_assistant"))
        self.assertEqual(response.status_code, 200)

        # Groq Generative AI banner & active model
        self.assertContains(response, "AI Planning Engine — Generative Urban Intelligence")
        self.assertContains(response, "Synthesize 10-section municipal development proposals")

        # 10 Generative Capabilities
        self.assertContains(response, "Urban Problem Analysis")
        self.assertContains(response, "Development Proposal Drafting")
        self.assertContains(response, "Planning Objective Suggestions")
        self.assertContains(response, "Strategy Recommendations")
        self.assertContains(response, "Budget &amp; Timeline Considerations")
        self.assertContains(response, "Project Summary Generation")
        self.assertContains(response, "Infrastructure Recommendations")
        self.assertContains(response, "Sustainable Development Strategies")
        self.assertContains(response, "Risks &amp; Constraints Analysis")
        self.assertContains(response, "Implementation Roadmap")

        # Transfer action button
        self.assertContains(response, "Transfer to City Planning Proposal Draft")

    @patch("ai_engine.services.ai_orchestrator.is_groq_configured", return_value=True)
    @patch("ai_engine.services.ai_orchestrator.GroqClientService.execute_completion")
    def test_planner_generates_proposal_via_ajax(self, mock_execute, mock_is_configured):
        mock_execute.return_value = {
            "success": True,
            "content": json.dumps({sec: f"Mocked {sec}" for sec in PLANNER_REQUIRED_SECTIONS}),
            "tokens_prompt": 300,
            "tokens_completion": 200,
            "total_tokens": 500,
            "latency_ms": 350,
            "model_name": "llama-3.3-70b-versatile",
            "error_category": "",
            "error_message": "",
        }

        self.client.login(username="workbench_planner", password=self.password)
        response = self.client.post(
            reverse("ai_engine:planner_assistant"),
            {
                "city_id": str(self.city.pk),
                "category": "HOUSING",
                "title": "Affordable Eco-Housing Initiative",
                "problem_statement": "Acute shortage of affordable energy-efficient housing",
                "proposed_strategies": "Construct modular solar-powered multi-family units",
                "capability": "Development Proposal Drafting",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertIn("proposal", data)
        for sec in PLANNER_REQUIRED_SECTIONS:
            self.assertIn(sec, data["proposal"])

    def test_non_planner_cannot_access_ai_assistant(self):
        self.client.login(username="workbench_viewer", password=self.password)
        response = self.client.get(reverse("ai_engine:planner_assistant"))
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_redirected_to_login(self):
        response = self.client.get(reverse("ai_engine:planner_assistant"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)


class AnalystAIInsightsViewTests(TestCase):
    """
    Automated tests for AI Data Insights console for Urban Analysts.
    """

    def setUp(self):
        self.password = "AnalystPass2026!"
        self.analyst = User.objects.create_user(
            username="analyst_insights_user",
            email="insights@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.viewer = User.objects.create_user(
            username="viewer_insights_user",
            email="viewer_ins@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        csv_file = SimpleUploadedFile(
            "transit.csv",
            b"corridor,speed,volume\nNorth,35,1200\nSouth,22,2400\n",
            content_type="text/csv",
        )
        self.dataset = Dataset.objects.create(
            title="Transit Corridor Speeds",
            category=Dataset.Category.TRANSPORTATION,
            file=csv_file,
            uploaded_by=self.analyst,
        )
        from datahub.services import process_dataset_ingestion
        process_dataset_ingestion(self.dataset)

    def test_analyst_accesses_ai_insights_console(self):
        self.client.login(username="analyst_insights_user", password=self.password)
        url = reverse("ai_engine:analyst_ai_insights")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AI Data Insights &amp; Predictive Diagnostics")
        self.assertContains(response, "Synthesize Insights")

    @patch("ai_engine.services.ai_orchestrator.is_groq_configured", return_value=True)
    @patch("ai_engine.services.ai_orchestrator.GroqClientService.execute_completion")
    def test_analyst_synthesizes_insights_via_post_with_mocked_groq(self, mock_execute, mock_is_configured):
        mock_execute.return_value = {
            "success": True,
            "content": json.dumps([
                {
                    "title": "Speed Degradation in South Corridor",
                    "insight_type": "CORRELATION",
                    "description": "High traffic volume correlates strongly with speed drop to 22 km/h.",
                    "metric_reference": "Speed Delta -37%",
                }
            ]),
            "tokens_prompt": 280,
            "tokens_completion": 140,
            "total_tokens": 420,
            "latency_ms": 310,
            "model_name": "llama-3.3-70b-versatile",
            "error_category": "",
            "error_message": "",
        }

        self.client.login(username="analyst_insights_user", password=self.password)
        url = reverse("ai_engine:analyst_ai_insights")
        response = self.client.post(
            f"{url}?dataset_id={self.dataset.pk}",
            {"action": "generate"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(DataInsight.objects.filter(dataset=self.dataset).exists())
        latest = DataInsight.objects.filter(dataset=self.dataset).first()
        self.assertIn("Speed Degradation", latest.title)

    def test_viewer_cannot_access_analyst_insights(self):
        self.client.login(username="viewer_insights_user", password=self.password)
        url = reverse("ai_engine:analyst_ai_insights")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)


class PublicViewerRecommendationsViewTests(TestCase):
    """
    Automated tests for Public Viewer AI Recommendations portal.
    """

    def setUp(self):
        self.password = "ViewerPass2026!"
        self.viewer = User.objects.create_user(
            username="public_citizen",
            email="citizen@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )
        self.analyst = User.objects.create_user(
            username="staff_analyst",
            email="staff@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )

        csv_file = SimpleUploadedFile("civic.csv", b"k,v\n1,2\n", content_type="text/csv")
        self.dataset = Dataset.objects.create(
            title="Civic Energy Grid",
            category=Dataset.Category.ENERGY,
            file=csv_file,
            uploaded_by=self.analyst,
        )

        self.published_rec = DataInsight.objects.create(
            title="Public Solar Microgrid Initiative",
            insight_type=DataInsight.InsightType.POLICY_SUGGESTION,
            dataset=self.dataset,
            description="Install community solar arrays in ward 4. Reduces peak grid reliance by 18%.",
            metric_reference="Energy Yield +18%",
            is_published=True,
            created_by=self.analyst,
        )

        self.draft_rec = DataInsight.objects.create(
            title="Internal Grid Tariff Restructuring",
            insight_type=DataInsight.InsightType.POLICY_SUGGESTION,
            dataset=self.dataset,
            description="Confidential preliminary pricing proposal. Internal review only.",
            metric_reference="Draft Pricing",
            is_published=False,
            created_by=self.analyst,
        )

    def test_viewer_can_view_published_recommendations(self):
        self.client.login(username="public_citizen", password=self.password)
        url = reverse("ai_engine:viewer_recommendations")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Published recommendation must be displayed
        self.assertContains(response, "Public Solar Microgrid Initiative")
        self.assertContains(response, "Reduces peak grid reliance by 18%.")

        # Unpublished draft must NOT be displayed
        self.assertNotContains(response, "Internal Grid Tariff Restructuring")

    def test_unauthenticated_user_redirected_from_viewer_recommendations(self):
        url = reverse("ai_engine:viewer_recommendations")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
