"""
UrbanVerse - Phase 9 End-to-End System Integration Test Suite
Validates the complete multi-application integration across all 7 Django apps:
1. Complete Project Lifecycle (Planner Proposal -> Admin Review/Approval -> Milestones -> Viewer Transparency)
2. Complete Data Pipeline (Upload -> Quality Validation -> Non-destructive Clean Versioning -> Analytics -> Reports)
3. Groq Generative AI System Orchestration (Planner Drafting -> Analyst Insights -> Admin Telemetry Auditing)
4. Full Role-Based Access Control Matrix (Admin, Planner, Analyst, Viewer route boundary isolation)
"""

import json
from unittest.mock import patch, MagicMock
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from accounts.models import User
from core.models import City, Department, AuditLog, Notification
from planning.models import Project, ProjectHistory, ProjectMilestone
from datahub.models import Dataset, DatasetVersion, DataValidationReport
from analytics.models import AnalyticsModelRun, DataInsight
from ai_engine.models import AIInteraction


class SystemIntegrationProjectLifecycleTests(TestCase):
    """
    End-to-End Test 1: Complete Municipal Project Approval & Milestone Lifecycle.
    Traces a project from Planner proposal inception through Admin review/approval,
    milestone progression, and final Public Viewer transparency display.
    """

    def setUp(self):
        self.password = "SecurePass2026!"
        self.admin = User.objects.create_superuser(
            username="lifecycle_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="lifecycle_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="lifecycle_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city = City.objects.create(
            name="Navi Mumbai",
            state="Maharashtra",
            country="India",
            geographic_area=344.00,
            population=1200000,
        )
        self.dept = Department.objects.create(
            name="Urban Mobility Authority",
            code="UMA",
            city=self.city,
        )

    def test_full_project_lifecycle_journey(self):
        # Step 1: Planner drafts a new City Planning Proposal as DRAFT
        self.client.login(username="lifecycle_planner", password=self.password)

        proposal_data = {
            "city": self.city.pk,
            "department": self.dept.pk,
            "title": "East-West Metro Link Corridor",
            "category": "TRANSPORTATION",
            "priority": "HIGH",
            "budget": "450000000.00",
            "problem_statement": "Severe congestion on connecting arterial expressways.",
            "description": "Construct elevated light-rail metro system linking 12 wards.",
            "objectives": "Reduce commuter transit time by 45%.",
            "proposed_strategies": "Phased track construction with multimodal feeder hubs.",
            "target_benefits": "Carry 250,000 daily commuters.",
            "start_date": "2026-06-01",
            "target_end_date": "2029-12-31",
            "action_type": "draft",
        }
        res_create = self.client.post(reverse("planning:planner_proposal_create"), proposal_data, follow=True)
        self.assertEqual(res_create.status_code, 200)

        project = Project.objects.filter(title="East-West Metro Link Corridor").first()
        self.assertIsNotNone(project)
        self.assertEqual(project.status, Project.Status.DRAFT)
        self.assertEqual(project.created_by, self.planner)

        # Step 2: Planner resubmits the draft proposal for administrative review
        res_submit = self.client.post(
            reverse("planning:planner_project_edit", kwargs={"pk": project.pk}),
            {
                "title": project.title,
                "city": self.city.pk,
                "department": self.dept.pk,
                "category": project.category,
                "priority": project.priority,
                "budget": str(project.budget),
                "progress_percentage": 0,
                "description": project.description,
                "action_type": "resubmit",
            },
            follow=True,
        )
        self.assertEqual(res_submit.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, Project.Status.PENDING_REVIEW)

        # Step 3: Public Viewer CANNOT see submitted/unapproved proposal
        self.client.login(username="lifecycle_viewer", password=self.password)
        res_viewer_before = self.client.get(reverse("planning:viewer_project_list"))
        self.assertNotContains(res_viewer_before, "East-West Metro Link Corridor")

        # Step 4: Admin reviews and approves the project
        self.client.login(username="lifecycle_admin", password=self.password)
        res_review = self.client.get(reverse("planning:admin_project_detail", kwargs={"pk": project.pk}))
        self.assertEqual(res_review.status_code, 200)

        res_approve = self.client.post(
            reverse("planning:admin_project_review", kwargs={"pk": project.pk}),
            {
                "decision": "APPROVE",
                "comments": "Municipal planning commission approved Phase 1 budget allocation.",
            },
            follow=True,
        )
        self.assertEqual(res_approve.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, Project.Status.APPROVED)

        # Step 5: Planner advances project to IN_PROGRESS and adds Milestone
        self.client.login(username="lifecycle_planner", password=self.password)
        res_milestone = self.client.post(
            reverse("planning:planner_milestone_add", kwargs={"pk": project.pk}),
            {
                "title": "Geotechnical Survey Complete",
                "target_date": "2026-09-30",
                "description": "Borehole testing and soil mechanics report finalized.",
                "order": 1,
            },
            follow=True,
        )
        self.assertEqual(res_milestone.status_code, 200)

        milestone = ProjectMilestone.objects.filter(project=project, title="Geotechnical Survey Complete").first()
        self.assertIsNotNone(milestone)

        # Admin toggles the milestone to completed
        self.client.login(username="lifecycle_admin", password=self.password)
        res_toggle = self.client.post(
            reverse("planning:admin_milestone_toggle", kwargs={"project_pk": project.pk, "milestone_pk": milestone.pk}),
            follow=True,
        )
        self.assertEqual(res_toggle.status_code, 200)
        milestone.refresh_from_db()
        self.assertTrue(milestone.is_completed)

        # Step 6: Public Viewer CAN now see the approved, active project with full transparency
        self.client.login(username="lifecycle_viewer", password=self.password)
        res_viewer_after = self.client.get(reverse("planning:viewer_project_list"))
        self.assertEqual(res_viewer_after.status_code, 200)
        self.assertContains(res_viewer_after, "East-West Metro Link Corridor")

        res_viewer_detail = self.client.get(reverse("planning:viewer_project_detail", kwargs={"pk": project.pk}))
        self.assertEqual(res_viewer_detail.status_code, 200)
        self.assertContains(res_viewer_detail, "East-West Metro Link Corridor")
        self.assertContains(res_viewer_detail, "Geotechnical Survey Complete")


class SystemIntegrationDataPipelineTests(TestCase):
    """
    End-to-End Test 2: Complete Data Pipeline Integration.
    Uploads dataset -> runs validation -> performs non-destructive cleaning ->
    executes analytics model run -> generates reports.
    """

    def setUp(self):
        self.password = "SecurePass2026!"
        self.analyst = User.objects.create_user(
            username="pipeline_analyst",
            email="analyst@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.city = City.objects.create(
            name="Pune",
            state="Maharashtra",
            country="India",
            geographic_area=331.00,
            population=3500000,
        )

    def test_full_data_engineering_and_analytics_pipeline(self):
        self.client.login(username="pipeline_analyst", password=self.password)

        # 1. Dataset Upload
        raw_csv = (
            b"ward_id,zone_name,energy_kwh,peak_load_kw\n"
            b"1,Shivajinagar,4500,1200\n"
            b"2,Kothrud,5200,1400\n"
            b"2,Kothrud,5200,1400\n"  # Duplicate row
            b"3,Hadapsar,,1600\n"      # Missing value
            b"4,Viman Nagar,6100,1750\n"
        )
        csv_file = SimpleUploadedFile("pune_energy.csv", raw_csv, content_type="text/csv")

        upload_data = {
            "title": "Pune Ward Energy Consumption",
            "category": Dataset.Category.ENERGY,
            "city": self.city.pk,
            "description": "Smart grid sensor telemetry across central urban wards.",
            "data_source": "Municipal Smart Meter Grid",
            "is_public": True,
            "file": csv_file,
        }
        res_upload = self.client.post(reverse("datahub:dataset_upload"), upload_data, follow=True)
        self.assertEqual(res_upload.status_code, 200)

        dataset = Dataset.objects.filter(title="Pune Ward Energy Consumption").first()
        self.assertIsNotNone(dataset)
        self.assertEqual(dataset.row_count, 5)

        # 2. Automated Data Quality Validation
        res_val = self.client.post(reverse("datahub:validation_run", kwargs={"pk": dataset.pk}), follow=True)
        self.assertEqual(res_val.status_code, 200)
        report = dataset.validation_reports.first()
        self.assertIsNotNone(report)
        self.assertEqual(report.duplicate_rows_count, 1)
        self.assertEqual(report.missing_values_count, 1)

        # 3. Non-Destructive Data Cleaning (creates new DatasetVersion without overwriting raw file)
        res_clean = self.client.post(
            reverse("datahub:dataset_clean", kwargs={"pk": dataset.pk}),
            {
                "drop_duplicates": "on",
                "missing_strategy": "drop",
                "fill_method": "mean",
            },
            follow=True,
        )
        self.assertEqual(res_clean.status_code, 200)
        self.assertTrue(dataset.versions.filter(version_type=DatasetVersion.VersionType.CLEANED).exists())

        # 4. Urban Analytics Visualizations & Hub
        res_analytics = self.client.get(f"{reverse('analytics:urban_analytics')}?dataset_id={dataset.pk}")
        self.assertEqual(res_analytics.status_code, 200)
        self.assertContains(res_analytics, "Pune Ward Energy Consumption")

        # 5. Export Report
        res_export = self.client.get(f"{reverse('reports:analyst_export_csv')}?type=datasets")
        self.assertEqual(res_export.status_code, 200)
        self.assertEqual(res_export["Content-Type"], "text/csv")
        self.assertIn("Pune Ward Energy Consumption", res_export.content.decode("utf-8"))


class SystemIntegrationGroqAITests(TestCase):
    """
    End-to-End Test 3: Groq Generative AI System Orchestration.
    Validates end-to-end integration of Planner AI Assistant, Analyst AI Insights,
    and Admin AI Telemetry & Monitoring.
    """

    def setUp(self):
        self.password = "SecurePass2026!"
        self.admin = User.objects.create_superuser(
            username="ai_sys_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="ai_sys_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.city = City.objects.create(
            name="Bengaluru",
            state="Karnataka",
            country="India",
            geographic_area=741.00,
            population=8400000,
        )

    @patch("ai_engine.services.ai_orchestrator.is_groq_configured", return_value=True)
    @patch("ai_engine.services.ai_orchestrator.GroqClientService.execute_completion")
    def test_planner_ai_synthesis_and_transfer_journey(self, mock_execute, mock_is_configured):
        mock_execute.return_value = {
            "success": True,
            "content": json.dumps({
                "executive_summary": "Comprehensive Outer Ring Road BRT and Transit Expansion.",
                "existing_problem": "Acute traffic gridlock on tech corridors during peak hours.",
                "proposed_solution": "Deploy 45 km dedicated high-capacity electric bus corridors.",
                "infrastructure_requirements": "Grade-separated lanes, off-board smart ticketing kiosks.",
                "environmental_impact": "Reduces corridor carbon emissions by 34,000 tons annually.",
                "estimated_timeline": "Phased implementation across 36 months.",
                "expected_outcomes": "Shortens average commute by 28 minutes.",
                "risks_and_constraints": "Utility relocation along median lanes.",
                "sustainability_considerations": "100% zero-emission electric bus fleet powered by solar microgrid.",
                "recommended_next_steps": "Initiate topographic survey and tender pre-qualification.",
            }),
            "tokens_prompt": 480,
            "tokens_completion": 350,
            "total_tokens": 830,
            "latency_ms": 410,
            "model_name": "llama-3.3-70b-versatile",
            "error_category": "",
            "error_message": "",
        }

        self.client.login(username="ai_sys_planner", password=self.password)

        # Planner generates structured proposal via AJAX
        res_ai = self.client.post(
            reverse("ai_engine:planner_ai_assistant"),
            {
                "city_id": self.city.pk,
                "category": "TRANSPORTATION",
                "title": "Outer Ring Road Transit Modernization",
                "problem_statement": "Acute traffic gridlock on tech corridors during peak hours.",
                "proposed_strategies": "Deploy dedicated electric bus rapid transit lanes.",
                "capability": "Development Proposal Drafting",
            },
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(res_ai.status_code, 200)
        data = res_ai.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["proposal"]["expected_outcomes"], "Shortens average commute by 28 minutes.")

        # Verify AIInteraction telemetry was audited
        interaction = AIInteraction.objects.filter(user=self.planner).latest("created_at")
        self.assertEqual(interaction.status, AIInteraction.Status.SUCCESS)
        self.assertEqual(interaction.total_tokens, 830)
        self.assertEqual(interaction.user_role, "PLANNER")

        # Admin logs in and inspects the recorded telemetry in AI Monitoring
        self.client.login(username="ai_sys_admin", password=self.password)
        res_mon = self.client.get(reverse("ai_engine:admin_monitoring"))
        self.assertEqual(res_mon.status_code, 200)
        self.assertContains(res_mon, "Outer Ring Road Transit Modernization")
        self.assertContains(res_mon, "llama-3.3-70b-versatile")


class SystemIntegrationRBACMatrixTests(TestCase):
    """
    End-to-End Test 4: Full Role-Based Access Control (RBAC) Matrix.
    Verifies that all 4 roles are restricted to their authorized domains and
    cannot access cross-role administrator or analyst functions.
    """

    def setUp(self):
        self.password = "SecurePass2026!"
        self.admin = User.objects.create_superuser(
            username="matrix_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="matrix_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.analyst = User.objects.create_user(
            username="matrix_analyst",
            email="analyst@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.viewer = User.objects.create_user(
            username="matrix_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

    def test_admin_routes_isolation(self):
        # Viewers and Planners are blocked (403 Forbidden) from administrative dashboards
        admin_urls = [
            reverse("accounts:admin_dashboard"),
            reverse("accounts:user_list"),
            reverse("core:city_list"),
            reverse("planning:admin_project_list"),
            reverse("core:department_list"),
            reverse("ai_engine:admin_monitoring"),
            reverse("reports:admin_reports"),
            reverse("core:audit_log_list"),
        ]

        for u in admin_urls:
            # Test Viewer blocked
            self.client.login(username="matrix_viewer", password=self.password)
            res_v = self.client.get(u)
            self.assertEqual(res_v.status_code, 403, f"Viewer inappropriately accessed Admin URL: {u}")

            # Test Planner blocked
            self.client.login(username="matrix_planner", password=self.password)
            res_p = self.client.get(u)
            self.assertEqual(res_p.status_code, 403, f"Planner inappropriately accessed Admin URL: {u}")

            # Test Admin succeeds
            self.client.login(username="matrix_admin", password=self.password)
            res_a = self.client.get(u)
            self.assertEqual(res_a.status_code, 200, f"Admin failed to access URL: {u}")

    def test_analyst_data_routes_isolation(self):
        # Viewers cannot access data ingestion or cleaning execution endpoints
        analyst_urls = [
            reverse("accounts:analyst_dashboard"),
            reverse("datahub:dataset_list"),
            reverse("datahub:validation_list"),
            reverse("analytics:urban_analytics"),
            reverse("analytics:visualization"),
            reverse("analytics:sustainability_analytics"),
            reverse("ai_engine:analyst_ai_insights"),
            reverse("reports:analyst_reports"),
        ]

        for u in analyst_urls:
            self.client.login(username="matrix_viewer", password=self.password)
            res_v = self.client.get(u)
            self.assertEqual(res_v.status_code, 403, f"Viewer inappropriately accessed Analyst URL: {u}")

            self.client.login(username="matrix_analyst", password=self.password)
            res_an = self.client.get(u)
            self.assertEqual(res_an.status_code, 200, f"Analyst failed to access URL: {u}")

    def test_planner_routes_isolation(self):
        # Viewers cannot access proposal drafting or planning assistant
        planner_urls = [
            reverse("accounts:planner_dashboard"),
            reverse("planning:planner_city_planning"),
            reverse("planning:planner_proposal_create"),
            reverse("planning:planner_my_projects"),
            reverse("planning:planner_all_projects"),
            reverse("ai_engine:planner_ai_assistant"),
            reverse("planning:planner_infrastructure"),
            reverse("reports:planner_reports"),
        ]

        for u in planner_urls:
            self.client.login(username="matrix_viewer", password=self.password)
            res_v = self.client.get(u)
            self.assertEqual(res_v.status_code, 403, f"Viewer inappropriately accessed Planner URL: {u}")

            self.client.login(username="matrix_planner", password=self.password)
            res_pl = self.client.get(u)
            self.assertEqual(res_pl.status_code, 200, f"Planner failed to access URL: {u}")

    def test_public_viewer_authorized_routes(self):
        # All Public Viewer routes are accessible to Viewer
        viewer_urls = [
            reverse("accounts:viewer_dashboard"),
            reverse("planning:viewer_project_list"),
            reverse("planning:viewer_sustainability"),
            reverse("analytics:viewer_analytics"),
            reverse("ai_engine:viewer_recommendations"),
            reverse("reports:viewer_reports"),
        ]

        self.client.login(username="matrix_viewer", password=self.password)
        for u in viewer_urls:
            res = self.client.get(u)
            self.assertEqual(res.status_code, 200, f"Viewer failed to access public URL: {u}")
