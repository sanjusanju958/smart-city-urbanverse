"""
UrbanVerse - Reports Automated Test Suite
Phase 4: Administrative Reporting Engine & CSV Data Export Tests.
"""

from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from core.models import City, Department, AuditLog
from planning.models import (
    Project,
    InfrastructureProposal,
    SustainabilityInitiative,
    ProjectMilestone,
)
from reports.models import ReportExportLog


class AdminReportsTests(TestCase):
    """
    Tests for administrative reporting dashboards and dynamic CSV exports.
    """

    def setUp(self):
        self.password = "ReportAdminPass1!"
        self.admin = User.objects.create_superuser(
            username="report_admin",
            email="report_admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.analyst = User.objects.create_user(
            username="report_analyst",
            email="analyst@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )

        self.city = City.objects.create(
            name="Pune Smart District",
            state="Maharashtra",
            country="India",
            population=7200000,
            geographic_area=Decimal("331.26"),
        )
        self.dept = Department.objects.create(
            name="Water Works Agency",
            code="WATER",
            city=self.city,
        )
        self.project = Project.objects.create(
            title="Rainwater Harvesting Grid",
            city=self.city,
            department=self.dept,
            category=Project.Category.WATER_SANITATION,
            status=Project.Status.APPROVED,
            budget=Decimal("7500000.00"),
            created_by=self.admin,
        )

    def test_non_admin_cannot_access_reports_dashboard_or_export(self):
        self.client.login(username="report_analyst", password=self.password)

        response_dash = self.client.get(reverse("reports:admin_reports"))
        self.assertEqual(response_dash.status_code, 403)

        response_export = self.client.get(reverse("reports:admin_export_csv") + "?type=projects")
        self.assertEqual(response_export.status_code, 403)

    def test_admin_accesses_reports_dashboard_metrics(self):
        self.client.login(username="report_admin", password=self.password)
        response = self.client.get(reverse("reports:admin_reports"))
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context["total_projects"], 1)
        self.assertEqual(response.context["total_budget"], Decimal("7500000.00"))
        self.assertEqual(response.context["approved_projects_count"], 1)
        self.assertEqual(response.context["total_cities"], 1)
        self.assertEqual(response.context["total_departments"], 1)

        self.assertContains(response, "Pune Smart District")
        self.assertContains(response, "Water Works Agency")

    def test_export_projects_csv(self):
        self.client.login(username="report_admin", password=self.password)
        response = self.client.get(reverse("reports:admin_export_csv") + "?type=projects")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment; filename=", response["Content-Disposition"])

        content = response.content.decode("utf-8")
        self.assertIn("Project Code,Title,City,Department", content)
        self.assertIn("Rainwater Harvesting Grid", content)
        self.assertIn("Pune Smart District", content)

        # Check export log recorded
        self.assertTrue(
            ReportExportLog.objects.filter(
                report_type=ReportExportLog.ReportType.PROJECTS,
                records_exported=1,
            ).exists()
        )
        # Check audit log recorded
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.REPORT_EXPORT,
            ).exists()
        )

    def test_export_cities_and_departments_csv(self):
        self.client.login(username="report_admin", password=self.password)

        # Cities CSV
        response_cities = self.client.get(reverse("reports:admin_export_csv") + "?type=cities")
        self.assertEqual(response_cities.status_code, 200)
        self.assertIn("Pune Smart District", response_cities.content.decode("utf-8"))

        # Departments CSV
        response_dept = self.client.get(reverse("reports:admin_export_csv") + "?type=departments")
        self.assertEqual(response_dept.status_code, 200)
        self.assertIn("Water Works Agency", response_dept.content.decode("utf-8"))

    def test_invalid_export_type_returns_400(self):
        self.client.login(username="report_admin", password=self.password)
        response = self.client.get(reverse("reports:admin_export_csv") + "?type=unsupported_dataset")
        self.assertEqual(response.status_code, 400)


class PlannerReportsTests(TestCase):
    """
    Phase 5: Automated tests for Government Planner Reports Dashboard and
    CSV data exports with strict private draft isolation.
    """

    def setUp(self):
        self.password = "PlannerRepSecure26!"
        self.planner_1 = User.objects.create_user(
            username="rep_planner_one",
            email="p1_rep@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.planner_2 = User.objects.create_user(
            username="rep_planner_two",
            email="p2_rep@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="rep_viewer",
            email="viewer_rep@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city = City.objects.create(
            name="Mysuru Smart Heritage",
            state="Karnataka",
            country="India",
            population=1200000,
            geographic_area=Decimal("128.40"),
        )

        # Planner 1: 1 approved project, 1 draft project
        self.proj_p1_app = Project.objects.create(
            title="Mysuru Palace EV Transit",
            city=self.city,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.APPROVED,
            budget=Decimal("5000000.00"),
            created_by=self.planner_1,
        )
        self.proj_p1_draft = Project.objects.create(
            title="Chamundi Hill Solar Canopy",
            city=self.city,
            category=Project.Category.SUSTAINABILITY,
            status=Project.Status.DRAFT,
            budget=Decimal("2000000.00"),
            created_by=self.planner_1,
        )

        # Planner 2: 1 draft project (strictly private to Planner 2)
        self.proj_p2_draft = Project.objects.create(
            title="Planner 2 Confidential Blueprint",
            city=self.city,
            category=Project.Category.SMART_GOVERNANCE,
            status=Project.Status.DRAFT,
            budget=Decimal("9000000.00"),
            created_by=self.planner_2,
        )

        # Infrastructure proposal for Planner 1
        self.infra_p1 = InfrastructureProposal.objects.create(
            title="Mysuru Ring Road Overpass",
            city=self.city,
            category=InfrastructureProposal.Category.TRANSPORTATION_ROADS,
            estimated_budget=Decimal("15000000.00"),
            status=InfrastructureProposal.Status.SUBMITTED,
            requirements="Grade separator at outer junction.",
            expected_outcomes="Eliminate peak vehicle bottlenecks.",
            created_by=self.planner_1,
        )

        # Sustainability initiative for Planner 1
        self.sustain_p1 = SustainabilityInitiative.objects.create(
            title="Karanji Lake Bio-Purification",
            city=self.city,
            focus_area=SustainabilityInitiative.FocusArea.WATER_CONSERVATION,
            status=SustainabilityInitiative.Status.ACTIVE,
            description="Wetland floating reedbeds to filter runoff.",
            targets="Treat 500,000 liters/day naturally.",
            expected_benefits="Restore aquatic bird biodiversity.",
            created_by=self.planner_1,
        )

        # Milestone for Planner 1's approved project
        self.milestone_p1 = ProjectMilestone.objects.create(
            project=self.proj_p1_app,
            title="Feasibility Study Sign-off",
            target_date=timezone.now().date(),
            is_completed=True,
            completed_at=timezone.now(),
            order=1,
        )

    def test_planner_accesses_reports_dashboard_scoped_to_own_portfolio(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_reports"))
        self.assertEqual(response.status_code, 200)

        # Metrics strictly scoped to Planner 1
        self.assertEqual(response.context["total_projects"], 2)
        self.assertEqual(response.context["total_budget"], Decimal("7000000.00"))
        self.assertEqual(response.context["approved_count"], 1)
        self.assertEqual(response.context["total_infra"], 1)
        self.assertEqual(response.context["total_sustain"], 1)
        self.assertEqual(response.context["total_milestones"], 1)
        self.assertEqual(response.context["completed_milestones"], 1)

        # Planner 2's data must not be visible
        self.assertNotContains(response, "Planner 2 Confidential Blueprint")

    def test_non_planner_cannot_access_planner_reports(self):
        self.client.login(username="rep_viewer", password=self.password)
        response = self.client.get(reverse("reports:planner_reports"))
        self.assertEqual(response.status_code, 403)

    def test_export_planner_projects_csv_excludes_other_planners_drafts(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_export_csv") + "?type=my_projects")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")

        content = response.content.decode("utf-8")
        self.assertIn("Mysuru Palace EV Transit", content)
        self.assertIn("Chamundi Hill Solar Canopy", content)
        # Verify Planner 2's draft is not leaked
        self.assertNotIn("Planner 2 Confidential Blueprint", content)

    def test_export_planner_infrastructure_csv(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_export_csv") + "?type=infrastructure")
        self.assertEqual(response.status_code, 200)

        content = response.content.decode("utf-8")
        self.assertIn("Mysuru Ring Road Overpass", content)
        self.assertIn("15000000.00", content)

    def test_export_planner_sustainability_csv(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_export_csv") + "?type=sustainability")
        self.assertEqual(response.status_code, 200)

        content = response.content.decode("utf-8")
        self.assertIn("Karanji Lake Bio-Purification", content)
        self.assertIn("Water Conservation", content)

    def test_export_planner_milestones_csv(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_export_csv") + "?type=milestones")
        self.assertEqual(response.status_code, 200)

        content = response.content.decode("utf-8")
        self.assertIn("Feasibility Study Sign-off", content)
        self.assertIn("Yes", content)

    def test_invalid_planner_export_type_returns_400(self):
        self.client.login(username="rep_planner_one", password=self.password)
        response = self.client.get(reverse("reports:planner_export_csv") + "?type=unknown_type")
        self.assertEqual(response.status_code, 400)


class AnalystReportsTests(TestCase):
    """
    Phase 6: Automated tests for Urban Analyst Reports and CSV Exports.
    """

    def setUp(self):
        self.password = "AnalystReports2026!"
        self.analyst = User.objects.create_user(
            username="analyst_reporter",
            email="analyst_rep@urbanverse.local",
            password=self.password,
            role=User.Role.ANALYST,
        )
        self.viewer = User.objects.create_user(
            username="viewer_reporter",
            email="viewer_rep@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        from django.core.files.uploadedfile import SimpleUploadedFile
        from datahub.models import Dataset, DataValidationReport
        from analytics.models import AnalyticsModelRun, DataInsight

        f = SimpleUploadedFile("ds.csv", b"a,b\n1,2\n", content_type="text/csv")
        self.dataset = Dataset.objects.create(
            title="City Energy Audit",
            category=Dataset.Category.ENERGY,
            file=f,
            uploaded_by=self.analyst,
            row_count=2,
            column_count=2,
            status=Dataset.Status.VALIDATED,
        )

        self.val_report = DataValidationReport.objects.create(
            dataset=self.dataset,
            validated_by=self.analyst,
            total_records=2,
            valid_records=2,
            invalid_records=0,
            quality_score=Decimal("100.00"),
        )

        self.analytics_run = AnalyticsModelRun.objects.create(
            title="Energy Peak Model",
            domain=AnalyticsModelRun.Domain.ENERGY,
            dataset=self.dataset,
            executed_by=self.analyst,
            is_published=True,
        )

        self.insight = DataInsight.objects.create(
            title="Grid Load Alert",
            insight_type=DataInsight.InsightType.ANOMALY,
            dataset=self.dataset,
            created_by=self.analyst,
            is_published=True,
        )

    def test_analyst_accesses_reports_hub(self):
        self.client.login(username="analyst_reporter", password=self.password)
        url = reverse("reports:analyst_reports")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Urban Analyst Reports Center")
        self.assertContains(response, "City Energy Audit")

    def test_analyst_exports_datasets_csv(self):
        self.client.login(username="analyst_reporter", password=self.password)
        url = reverse("reports:analyst_reports_export_csv") + "?type=datasets"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("City Energy Audit", content)
        self.assertIn("Energy & Power Grids", content)

    def test_analyst_exports_validation_csv(self):
        self.client.login(username="analyst_reporter", password=self.password)
        url = reverse("reports:analyst_reports_export_csv") + "?type=validation"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("100.00%", content)

    def test_viewer_cannot_access_analyst_reports(self):
        self.client.login(username="viewer_reporter", password=self.password)
        url = reverse("reports:analyst_reports")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)


class PublicViewerReportsTests(TestCase):
    """
    Phase 7: Automated tests for Public Viewer Reports catalog and downloads.
    """

    def setUp(self):
        self.password = "ViewerReports2026!"
        self.viewer = User.objects.create_user(
            username="citizen_reader",
            email="reader@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )
        self.admin = User.objects.create_superuser(
            username="bulletin_admin",
            email="bulletin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )

        from django.core.files.uploadedfile import SimpleUploadedFile
        from reports.models import PublishedReport

        doc_file = SimpleUploadedFile("clean_energy_bulletin.pdf", b"%PDF-1.4 mock pdf data", content_type="application/pdf")
        self.public_report = PublishedReport.objects.create(
            title="Indore Clean Energy Annual Review 2026",
            report_category=PublishedReport.ReportCategory.SUSTAINABILITY,
            summary="Public summary of renewable energy transition in Indore.",
            is_public=True,
            file=doc_file,
            published_by=self.admin,
        )

        self.internal_report = PublishedReport.objects.create(
            title="Classified Municipal Budget Audit",
            report_category=PublishedReport.ReportCategory.CITY_DEVELOPMENT,
            summary="Confidential internal government audit notes.",
            is_public=False,
            published_by=self.admin,
        )

    def test_viewer_accesses_public_reports_catalog(self):
        self.client.login(username="citizen_reader", password=self.password)
        url = reverse("reports:viewer_reports")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Public report must be present
        self.assertContains(response, "Indore Clean Energy Annual Review 2026")

        # Internal unapproved report must NOT be present
        self.assertNotContains(response, "Classified Municipal Budget Audit")

    def test_viewer_downloads_public_report_file(self):
        self.client.login(username="citizen_reader", password=self.password)
        url = reverse("reports:viewer_report_download", kwargs={"pk": self.public_report.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

    def test_viewer_cannot_download_private_report(self):
        self.client.login(username="citizen_reader", password=self.password)
        url = reverse("reports:viewer_report_download", kwargs={"pk": self.internal_report.pk})
        response = self.client.get(url)
        # Should 404 since query filters is_public=True
        self.assertEqual(response.status_code, 404)


