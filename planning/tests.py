"""
UrbanVerse - Planning Automated Test Suite
Phase 4: Admin Project Overview, Creation, Approval Workflow, History, and Milestones.
"""

from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError

from accounts.models import User
from core.models import City, Department, AuditLog, Notification
from planning.models import (
    Project,
    ProjectHistory,
    ProjectMilestone,
    InfrastructureProposal,
    SustainabilityInitiative,
)


class PlanningModelUnitTests(TestCase):
    """
    Tests model validation, automatic code generation, and relations.
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username="planner_user",
            email="planner@urbanverse.local",
            password="TestPassword123!",
            role=User.Role.PLANNER,
        )
        self.city = City.objects.create(
            name="Smart Ahmedabad",
            state="Gujarat",
            country="India",
            population=8500000,
            geographic_area=Decimal("464.16"),
        )
        self.dept = Department.objects.create(
            name="Clean Mobility",
            code="MOBILITY",
            city=self.city,
        )

    def test_project_code_auto_generation(self):
        project = Project.objects.create(
            title="Electric Bus Rapid Transit",
            city=self.city,
            department=self.dept,
            category=Project.Category.TRANSPORTATION,
            priority=Project.Priority.HIGH,
            budget=Decimal("50000000.00"),
            created_by=self.user,
        )
        self.assertTrue(project.code.startswith("PRJ-"))
        self.assertIn("SMA", project.code)

    def test_project_negative_budget_raises_validation_error(self):
        project = Project(
            title="Invalid Budget Project",
            city=self.city,
            budget=Decimal("-1000.00"),
        )
        with self.assertRaises(ValidationError):
            project.full_clean()

    def test_project_end_date_before_start_date_raises_validation_error(self):
        today = timezone.now().date()
        yesterday = today - timezone.timedelta(days=1)
        project = Project(
            title="Invalid Date Project",
            city=self.city,
            start_date=today,
            end_date=yesterday,
        )
        with self.assertRaises(ValidationError):
            project.full_clean()


class AdminProjectWorkflowTests(TestCase):
    """
    Tests administrative project overview, creation, and approval lifecycles.
    """

    def setUp(self):
        self.password = "SecureAdmin2026!"
        self.admin = User.objects.create_superuser(
            username="plan_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner = User.objects.create_user(
            username="test_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.viewer = User.objects.create_user(
            username="test_viewer",
            email="viewer@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )

        self.city = City.objects.create(
            name="Hyderabad Eco City",
            state="Telangana",
            country="India",
            population=10000000,
            geographic_area=Decimal("650.00"),
        )
        self.dept = Department.objects.create(
            name="Renewable Energy Board",
            code="ENERGY",
            city=self.city,
        )

        self.project = Project.objects.create(
            title="Solar Rooftop Initiative",
            city=self.city,
            department=self.dept,
            category=Project.Category.ENERGY,
            priority=Project.Priority.HIGH,
            budget=Decimal("12000000.00"),
            status=Project.Status.PENDING_REVIEW,
            created_by=self.planner,
            lead_planner=self.planner,
        )

    def test_non_admin_users_cannot_access_admin_project_overview(self):
        # Viewer blocked
        self.client.login(username="test_viewer", password=self.password)
        response = self.client.get(reverse("planning:admin_project_list"))
        self.assertEqual(response.status_code, 403)

        # Planner blocked from Admin route
        self.client.login(username="test_planner", password=self.password)
        response = self.client.get(reverse("planning:admin_project_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_project_overview_and_tabs(self):
        self.client.login(username="plan_admin", password=self.password)

        # All Projects tab
        response = self.client.get(reverse("planning:admin_project_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Solar Rooftop Initiative")
        self.assertContains(response, "Pending Approval")

        # Pending Tab
        response_pending = self.client.get(reverse("planning:admin_project_list") + "?tab=pending")
        self.assertEqual(response_pending.status_code, 200)
        self.assertContains(response_pending, "Solar Rooftop Initiative")

        # Completed Tab (empty state)
        response_completed = self.client.get(reverse("planning:admin_project_list") + "?tab=completed")
        self.assertEqual(response_completed.status_code, 200)
        self.assertContains(response_completed, "No municipal projects match this view")

    def test_admin_can_filter_projects_by_city_category_priority(self):
        self.client.login(username="plan_admin", password=self.password)

        # Filter matching city
        response = self.client.get(reverse("planning:admin_project_list"), {"city": self.city.id})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Solar Rooftop Initiative")

        # Filter mismatching category
        response_mismatch = self.client.get(reverse("planning:admin_project_list"), {"category": Project.Category.HOUSING})
        self.assertEqual(response_mismatch.status_code, 200)
        self.assertNotContains(response_mismatch, "Solar Rooftop Initiative")

    def test_admin_creates_project_with_pending_review_status(self):
        self.client.login(username="plan_admin", password=self.password)
        payload = {
            "title": "Smart Water Grid Phase 1",
            "city": self.city.id,
            "department": self.dept.id,
            "category": Project.Category.WATER_SANITATION,
            "priority": Project.Priority.CRITICAL,
            "budget": "25000000.00",
            "description": "Sensors and IoT valve monitoring across distribution grid.",
            "action_type": "submit",
        }
        response = self.client.post(reverse("planning:admin_project_create"), payload)
        self.assertEqual(response.status_code, 302)

        created_proj = Project.objects.get(title="Smart Water Grid Phase 1")
        self.assertEqual(created_proj.status, Project.Status.PENDING_REVIEW)
        self.assertEqual(created_proj.created_by, self.admin)

        # Check Audit Log created
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.PROJECT_CREATE,
                record_id=str(created_proj.id),
            ).exists()
        )

    def test_admin_creates_and_directly_approves_project(self):
        self.client.login(username="plan_admin", password=self.password)
        payload = {
            "title": "Autonomous Waste Sorting Plant",
            "city": self.city.id,
            "department": self.dept.id,
            "category": Project.Category.SUSTAINABILITY,
            "priority": Project.Priority.MEDIUM,
            "budget": "18000000.00",
            "description": "Robotics optical waste separation facility.",
            "action_type": "approve_direct",
        }
        response = self.client.post(reverse("planning:admin_project_create"), payload)
        self.assertEqual(response.status_code, 302)

        created_proj = Project.objects.get(title="Autonomous Waste Sorting Plant")
        self.assertEqual(created_proj.status, Project.Status.APPROVED)
        self.assertEqual(created_proj.approved_by, self.admin)
        self.assertIsNotNone(created_proj.approved_at)

    def test_admin_approval_decision_workflow(self):
        self.client.login(username="plan_admin", password=self.password)
        review_url = reverse("planning:admin_project_review", kwargs={"pk": self.project.pk})

        response = self.client.post(review_url, {
            "decision": "APPROVE",
            "comments": "Statutory review passed. Environmental assessment satisfactory.",
        })
        self.assertEqual(response.status_code, 302)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.APPROVED)
        self.assertEqual(self.project.approved_by, self.admin)
        self.assertIsNotNone(self.project.approved_at)

        # Verify Project History
        history_entry = self.project.history.first()
        self.assertEqual(history_entry.action, "APPROVED")
        self.assertEqual(history_entry.changed_by, self.admin)

        # Verify Notification dispatched to planner
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.planner,
                notification_type=Notification.NotificationType.SUCCESS,
            ).exists()
        )

        # Verify Audit Log
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.PROJECT_APPROVE,
                record_id=str(self.project.id),
            ).exists()
        )

    def test_admin_rejection_requires_mandatory_feedback(self):
        self.client.login(username="plan_admin", password=self.password)
        review_url = reverse("planning:admin_project_review", kwargs={"pk": self.project.pk})

        # Submit rejection without comments (must fail)
        response = self.client.post(review_url, {
            "decision": "REJECT",
            "comments": "",
        })
        self.assertEqual(response.status_code, 302)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.PENDING_REVIEW)  # Unchanged

        # Submit rejection with mandatory comments (must succeed)
        response_valid = self.client.post(review_url, {
            "decision": "REJECT",
            "comments": "Exceeds municipal fiscal year ceiling for solar grid expansion.",
        })
        self.assertEqual(response_valid.status_code, 302)

        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.REJECTED)
        self.assertIn("Exceeds municipal fiscal year ceiling", self.project.admin_feedback)

        # Verify danger notification sent
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.planner,
                notification_type=Notification.NotificationType.DANGER,
            ).exists()
        )

    def test_milestone_management(self):
        self.client.login(username="plan_admin", password=self.password)

        # Add milestone
        add_url = reverse("planning:admin_milestone_add", kwargs={"pk": self.project.pk})
        response = self.client.post(add_url, {
            "title": "Procurement of Photovoltaic Arrays",
            "description": "Issuing public tender for Tier-1 solar panels.",
            "target_date": "2026-12-31",
            "order": 1,
        })
        self.assertEqual(response.status_code, 302)

        milestone = ProjectMilestone.objects.get(project=self.project, title="Procurement of Photovoltaic Arrays")
        self.assertFalse(milestone.is_completed)

        # Toggle milestone completion
        toggle_url = reverse(
            "planning:admin_milestone_toggle",
            kwargs={"project_pk": self.project.pk, "milestone_pk": milestone.pk},
        )
        response_toggle = self.client.post(toggle_url)
        self.assertEqual(response_toggle.status_code, 302)

        milestone.refresh_from_db()
        self.assertTrue(milestone.is_completed)
        self.assertIsNotNone(milestone.completed_at)


class PlannerModuleIntegrationTests(TestCase):
    """
    Phase 5: Automated tests for Government Planner modules:
    City Planning, My Projects, All Projects, Infrastructure,
    Sustainability, Milestones, and private draft privacy.
    """

    def setUp(self):
        self.password = "PlannerPass123!"
        self.admin = User.objects.create_superuser(
            username="planner_test_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )
        self.planner_1 = User.objects.create_user(
            username="planner_one",
            email="p1@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.planner_2 = User.objects.create_user(
            username="planner_two",
            email="p2@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )

        self.city = City.objects.create(
            name="Jaipur Smart Pink City",
            state="Rajasthan",
            country="India",
            population=3800000,
            geographic_area=Decimal("484.50"),
        )
        self.dept = Department.objects.create(
            name="Heritage Urban Renewal",
            code="HERITAGE_DEPT",
            city=self.city,
        )

    def test_planner_creates_proposal_as_draft(self):
        self.client.login(username="planner_one", password=self.password)
        create_url = reverse("planning:planner_proposal_create")

        payload = {
            "title": "Hawa Mahal Pedestrian Plaza",
            "city": self.city.id,
            "department": self.dept.id,
            "category": Project.Category.OTHER,
            "priority": Project.Priority.MEDIUM,
            "budget": "4500000.00",
            "problem_statement": "Extreme motorized traffic congestion damages historic façade and creates pedestrian hazards.",
            "description": "Establish a vehicle-free cobblestone promenade with heritage lighting.",
            "proposed_strategies": "Reroute local transit via peripheral ring and implement electric shuttle buggies.",
            "location": "Badi Choupad, Old City",
            "action_type": "draft",
        }

        response = self.client.post(create_url, payload)
        self.assertEqual(response.status_code, 302)

        proposal = Project.objects.get(title="Hawa Mahal Pedestrian Plaza")
        self.assertEqual(proposal.status, Project.Status.DRAFT)
        self.assertEqual(proposal.created_by, self.planner_1)
        self.assertEqual(proposal.lead_planner, self.planner_1)
        self.assertIn("Extreme motorized traffic", proposal.problem_statement)

        # Check Audit Log
        self.assertTrue(
            AuditLog.objects.filter(
                action_type=AuditLog.ActionType.PROJECT_CREATE,
                record_id=str(proposal.id),
            ).exists()
        )

    def test_planner_submits_proposal_for_admin_review(self):
        self.client.login(username="planner_one", password=self.password)
        create_url = reverse("planning:planner_proposal_create")

        payload = {
            "title": "Metro Line 3 Phase 1",
            "city": self.city.id,
            "department": self.dept.id,
            "category": Project.Category.TRANSPORTATION,
            "priority": Project.Priority.CRITICAL,
            "budget": "85000000.00",
            "problem_statement": "Underground connectivity deficit in East corridor.",
            "description": "Subterranean metro transit connecting airport to railway terminus.",
            "proposed_strategies": "Tunnel boring machine excavation across 8 stations.",
            "location": "Airport to Railway Hub",
            "action_type": "submit_review",
        }

        response = self.client.post(create_url, payload)
        self.assertEqual(response.status_code, 302)

        proposal = Project.objects.get(title="Metro Line 3 Phase 1")
        self.assertEqual(proposal.status, Project.Status.PENDING_REVIEW)

        # Admin notification should be triggered
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.admin,
                notification_type=Notification.NotificationType.INFO,
            ).exists()
        )

    def test_planner_draft_privacy_enforced(self):
        # Planner 2 creates private draft
        proj_p2_draft = Project.objects.create(
            title="Planner 2 Secret Draft",
            city=self.city,
            category=Project.Category.SMART_GOVERNANCE,
            status=Project.Status.DRAFT,
            budget=Decimal("1000000.00"),
            created_by=self.planner_2,
        )

        # Planner 1 attempts to view Planner 2's draft (must 403 or 404)
        self.client.login(username="planner_one", password=self.password)
        detail_url = reverse("planning:planner_project_detail", kwargs={"pk": proj_p2_draft.pk})
        response = self.client.get(detail_url)
        self.assertIn(response.status_code, [403, 404])

        # Planner 1 attempts to edit Planner 2's draft (must 403 or 404)
        edit_url = reverse("planning:planner_project_edit", kwargs={"pk": proj_p2_draft.pk})
        response_edit = self.client.get(edit_url)
        self.assertIn(response_edit.status_code, [403, 404])

    def test_all_projects_view_excludes_other_planners_drafts(self):
        # Planner 1 project
        Project.objects.create(
            title="P1 Public Project",
            city=self.city,
            category=Project.Category.INFRASTRUCTURE,
            status=Project.Status.APPROVED,
            budget=Decimal("500000.00"),
            created_by=self.planner_1,
        )
        # Planner 2 projects: one approved, one draft
        Project.objects.create(
            title="P2 Approved Public Project",
            city=self.city,
            category=Project.Category.HOUSING,
            status=Project.Status.APPROVED,
            budget=Decimal("600000.00"),
            created_by=self.planner_2,
        )
        Project.objects.create(
            title="P2 Confidential Draft",
            city=self.city,
            category=Project.Category.HOUSING,
            status=Project.Status.DRAFT,
            budget=Decimal("700000.00"),
            created_by=self.planner_2,
        )

        # Planner 1 views All Projects catalog
        self.client.login(username="planner_one", password=self.password)
        response = self.client.get(reverse("planning:planner_all_projects"))
        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "P1 Public Project")
        self.assertContains(response, "P2 Approved Public Project")
        self.assertNotContains(response, "P2 Confidential Draft")

    def test_planner_cannot_edit_project_under_review_or_completed(self):
        review_proj = Project.objects.create(
            title="Under Review Urban Ring",
            city=self.city,
            category=Project.Category.INFRASTRUCTURE,
            status=Project.Status.PENDING_REVIEW,
            budget=Decimal("12000000.00"),
            created_by=self.planner_1,
        )

        self.client.login(username="planner_one", password=self.password)
        edit_url = reverse("planning:planner_project_edit", kwargs={"pk": review_proj.pk})
        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 302)  # Redirects with warning message

    def test_planner_resubmits_rejected_project(self):
        rejected_proj = Project.objects.create(
            title="Solar Farm Substation",
            city=self.city,
            category=Project.Category.ENERGY,
            status=Project.Status.REJECTED,
            admin_feedback="Insufficient environmental clearance documentation provided.",
            budget=Decimal("3500000.00"),
            created_by=self.planner_1,
        )

        self.client.login(username="planner_one", password=self.password)
        resubmit_url = reverse("planning:planner_project_resubmit", kwargs={"pk": rejected_proj.pk})

        response = self.client.post(resubmit_url, {
            "resubmission_notes": "Attached EIA certification from State Pollution Control Board.",
        })
        self.assertEqual(response.status_code, 302)

        rejected_proj.refresh_from_db()
        self.assertEqual(rejected_proj.status, Project.Status.PENDING_REVIEW)
        self.assertTrue(
            ProjectHistory.objects.filter(
                project=rejected_proj,
                action="RESUBMITTED",
            ).exists()
        )

    def test_infrastructure_proposal_workflow(self):
        self.client.login(username="planner_one", password=self.password)
        create_url = reverse("planning:planner_infrastructure_create")

        # Submit infrastructure proposal
        response = self.client.post(create_url, {
            "title": "Substation High-Voltage Ring",
            "city": self.city.id,
            "category": InfrastructureProposal.Category.ENERGY_INFRASTRUCTURE,
            "estimated_budget": "18000000.00",
            "requirements": "33kV underground armored cabling and SF6 gas insulated switchgear.",
            "expected_outcomes": "Zero brownout redundancy for hospital district.",
            "action_type": "submit",
        })
        self.assertEqual(response.status_code, 302)

        infra = InfrastructureProposal.objects.get(title="Substation High-Voltage Ring")
        self.assertEqual(infra.status, InfrastructureProposal.Status.SUBMITTED)
        self.assertEqual(infra.created_by, self.planner_1)

        # Detail view
        detail_url = reverse("planning:planner_infrastructure_detail", kwargs={"pk": infra.pk})
        response_detail = self.client.get(detail_url)
        self.assertEqual(response_detail.status_code, 200)
        self.assertContains(response_detail, "Substation High-Voltage Ring")
        self.assertContains(response_detail, "18000000.00")

    def test_sustainability_initiative_workflow(self):
        self.client.login(username="planner_one", password=self.password)
        create_url = reverse("planning:planner_sustainability_create")

        response = self.client.post(create_url, {
            "title": "Urban Biodiversity Corridor & Miyawaki Afforestation",
            "city": self.city.id,
            "focus_area": SustainabilityInitiative.FocusArea.GREEN_INFRASTRUCTURE,
            "status": SustainabilityInitiative.Status.PROPOSED,
            "description": "Establish native micro-forests along highway sound barriers.",
            "targets": "15,000 indigenous saplings planted across 4 wards by Q4.",
            "expected_benefits": "Carbon sequestration of 120 tons/year and 4°C microclimate cooling.",
        })
        self.assertEqual(response.status_code, 302)

        initiative = SustainabilityInitiative.objects.get(title="Urban Biodiversity Corridor & Miyawaki Afforestation")
        self.assertEqual(initiative.focus_area, SustainabilityInitiative.FocusArea.GREEN_INFRASTRUCTURE)

        # Detail view
        detail_url = reverse("planning:planner_sustainability_detail", kwargs={"pk": initiative.pk})
        response_detail = self.client.get(detail_url)
        self.assertEqual(response_detail.status_code, 200)
        self.assertContains(response_detail, "Miyawaki Afforestation")
        self.assertContains(response_detail, "Carbon sequestration of 120 tons/year")

    def test_planner_milestone_management(self):
        my_project = Project.objects.create(
            title="Canal Bank Promenade",
            city=self.city,
            category=Project.Category.SUSTAINABILITY,
            status=Project.Status.IN_PROGRESS,
            budget=Decimal("2000000.00"),
            created_by=self.planner_1,
        )

        self.client.login(username="planner_one", password=self.password)

        # Add milestone to own project
        add_url = reverse("planning:planner_milestone_add", kwargs={"pk": my_project.pk})
        response_add = self.client.post(add_url, {
            "title": "Embankment Reinforcement",
            "description": "Civil stabilization along 2km stretch.",
            "target_date": "2026-11-30",
            "order": 1,
        })
        self.assertEqual(response_add.status_code, 302)

        milestone = ProjectMilestone.objects.get(project=my_project, title="Embankment Reinforcement")
        self.assertFalse(milestone.is_completed)

        # Toggle milestone
        toggle_url = reverse(
            "planning:planner_milestone_toggle",
            kwargs={"project_pk": my_project.pk, "milestone_pk": milestone.pk},
        )
        response_toggle = self.client.post(toggle_url)
        self.assertEqual(response_toggle.status_code, 302)

        milestone.refresh_from_db()
        self.assertTrue(milestone.is_completed)


class PublicViewerPlanningTests(TestCase):
    """
    Phase 7: Automated tests for Public Viewer project catalog and sustainability views.
    Verifies strict read-only transparency and privacy filtering.
    """

    def setUp(self):
        self.password = "ViewerTestPass2026!"
        self.viewer = User.objects.create_user(
            username="citizen_viewer",
            email="citizen@urbanverse.local",
            password=self.password,
            role=User.Role.VIEWER,
        )
        self.planner = User.objects.create_user(
            username="civic_planner",
            email="planner@urbanverse.local",
            password=self.password,
            role=User.Role.PLANNER,
        )
        self.admin = User.objects.create_superuser(
            username="civic_admin",
            email="admin@urbanverse.local",
            password=self.password,
            role=User.Role.ADMIN,
        )

        self.city = City.objects.create(
            name="Mysuru Heritage City",
            state="Karnataka",
            country="India",
            population=1200000,
            geographic_area=Decimal("128.40"),
        )

        # Public approved project
        self.approved_proj = Project.objects.create(
            title="Mysuru Clean Riverwalk Corridor",
            code="PRJ-MYS-001",
            city=self.city,
            category=Project.Category.SUSTAINABILITY,
            status=Project.Status.APPROVED,
            budget=Decimal("5000000.00"),
            progress_percentage=40,
            objectives="Ecological restoration and public parkland development.",
            admin_feedback="Internal council note: Ensure riverbed soil tests verified.",
            created_by=self.planner,
        )
        self.milestone = ProjectMilestone.objects.create(
            project=self.approved_proj,
            title="Riverbed Soil Profiling",
            is_completed=True,
            order=1,
        )

        # Private draft project
        self.draft_proj = Project.objects.create(
            title="Classified Transit Monorail Draft",
            code="PRJ-MYS-DRAFT",
            city=self.city,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.DRAFT,
            budget=Decimal("50000000.00"),
            created_by=self.planner,
        )

        # Rejected project
        self.rejected_proj = Project.objects.create(
            title="Defunct Express Highway",
            code="PRJ-MYS-REJ",
            city=self.city,
            category=Project.Category.TRANSPORTATION,
            status=Project.Status.REJECTED,
            budget=Decimal("10000000.00"),
            admin_feedback="Rejected due to environmental violations.",
            created_by=self.planner,
        )

        # Sustainability initiatives
        self.active_sustain = SustainabilityInitiative.objects.create(
            title="Solar Rooftop Ward Grid",
            city=self.city,
            focus_area=SustainabilityInitiative.FocusArea.RENEWABLE_ENERGY,
            status=SustainabilityInitiative.Status.ACTIVE,
            targets="5MW installed rooftop PV systems.",
            created_by=self.planner,
        )
        self.proposed_sustain = SustainabilityInitiative.objects.create(
            title="Unapproved Carbon Offset Scheme",
            city=self.city,
            focus_area=SustainabilityInitiative.FocusArea.POLLUTION_REDUCTION,
            status=SustainabilityInitiative.Status.PROPOSED,
            targets="Internal preliminary proposal.",
            created_by=self.planner,
        )

    def test_viewer_project_list_strictly_isolates_public_statuses(self):
        self.client.login(username="citizen_viewer", password=self.password)
        url = reverse("planning:viewer_project_list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Approved project must be visible
        self.assertContains(response, "Mysuru Clean Riverwalk Corridor")

        # Draft and rejected projects must NEVER be visible
        self.assertNotContains(response, "Classified Transit Monorail Draft")
        self.assertNotContains(response, "Defunct Express Highway")

    def test_viewer_project_detail_shows_public_info_and_hides_admin_feedback(self):
        self.client.login(username="citizen_viewer", password=self.password)
        url = reverse("planning:viewer_project_detail", kwargs={"pk": self.approved_proj.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Public details & milestone
        self.assertContains(response, "Mysuru Clean Riverwalk Corridor")
        self.assertContains(response, "Ecological restoration and public parkland development.")
        self.assertContains(response, "Riverbed Soil Profiling")

        # Admin feedback must NOT be exposed to viewer
        self.assertNotContains(response, "Internal council note: Ensure riverbed soil tests verified.")

    def test_viewer_cannot_access_draft_or_rejected_project_detail(self):
        self.client.login(username="citizen_viewer", password=self.password)
        draft_url = reverse("planning:viewer_project_detail", kwargs={"pk": self.draft_proj.pk})
        response_draft = self.client.get(draft_url)
        self.assertEqual(response_draft.status_code, 404)

        rej_url = reverse("planning:viewer_project_detail", kwargs={"pk": self.rejected_proj.pk})
        response_rej = self.client.get(rej_url)
        self.assertEqual(response_rej.status_code, 404)

    def test_viewer_sustainability_isolates_active_initiatives(self):
        self.client.login(username="citizen_viewer", password=self.password)
        url = reverse("planning:viewer_sustainability")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Active initiative visible
        self.assertContains(response, "Solar Rooftop Ward Grid")

        # Proposed unapproved initiative NOT visible
        self.assertNotContains(response, "Unapproved Carbon Offset Scheme")

    def test_viewer_cannot_submit_project_proposals(self):
        self.client.login(username="citizen_viewer", password=self.password)
        url = reverse("planning:planner_proposal_create")
        response = self.client.post(url, {"title": "Unauthorized Proposal"})
        self.assertEqual(response.status_code, 403)


