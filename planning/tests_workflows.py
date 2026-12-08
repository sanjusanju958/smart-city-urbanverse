"""
UrbanVerse - Planning workflow tests:
editing and review of infrastructure proposals and sustainability initiatives.
"""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from core.models import City, AuditLog, Notification
from planning.models import InfrastructureProposal, SustainabilityInitiative


class _Base(TestCase):
    def setUp(self):
        pw = "WorkflowPass2026!"
        self.pw = pw
        self.admin = User.objects.create_user("wf_admin", "wf_admin@uv.local", pw, role=User.Role.ADMIN)
        self.planner = User.objects.create_user("wf_planner", "wf_planner@uv.local", pw, role=User.Role.PLANNER)
        self.other_planner = User.objects.create_user("wf_planner2", "wf_planner2@uv.local", pw, role=User.Role.PLANNER)
        self.viewer = User.objects.create_user("wf_viewer", "wf_viewer@uv.local", pw, role=User.Role.VIEWER)
        self.city = City.objects.create(
            name="Workflow City", state="Karnataka", country="India",
            population=1000000, geographic_area=Decimal("120.00"),
        )

    def login(self, user):
        self.client.login(username=user.username, password=self.pw)


class InfrastructureWorkflowTests(_Base):
    def _proposal(self, status=InfrastructureProposal.Status.DRAFT, owner=None):
        return InfrastructureProposal.objects.create(
            title="Ring Road Upgrade",
            city=self.city,
            category=InfrastructureProposal.Category.TRANSPORTATION_ROADS,
            requirements="Four lane carriageway",
            estimated_budget=Decimal("5000000"),
            status=status,
            created_by=owner or self.planner,
        )

    def _payload(self, **extra):
        data = {
            "title": "Ring Road Upgrade v2",
            "city": self.city.pk,
            "project": "",
            "category": InfrastructureProposal.Category.TRANSPORTATION_ROADS,
            "estimated_budget": "6000000",
            "requirements": "Six lane carriageway",
            "expected_outcomes": "Reduced congestion",
        }
        data.update(extra)
        return data

    def test_owner_can_edit_draft(self):
        p = self._proposal()
        self.login(self.planner)
        self.assertEqual(self.client.get(reverse("planning:planner_infrastructure_edit", args=[p.pk])).status_code, 200)
        resp = self.client.post(
            reverse("planning:planner_infrastructure_edit", args=[p.pk]),
            self._payload(action_type="draft"),
        )
        self.assertRedirects(resp, reverse("planning:planner_infrastructure_detail", args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.title, "Ring Road Upgrade v2")
        self.assertEqual(p.estimated_budget, Decimal("6000000"))
        self.assertEqual(p.status, InfrastructureProposal.Status.DRAFT)
        self.assertTrue(AuditLog.objects.filter(action_type=AuditLog.ActionType.INFRA_UPDATE).exists())

    def test_submit_from_edit_notifies_admins(self):
        p = self._proposal()
        self.login(self.planner)
        self.client.post(reverse("planning:planner_infrastructure_edit", args=[p.pk]), self._payload(action_type="submit"))
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.SUBMITTED)
        self.assertTrue(Notification.objects.filter(recipient=self.admin, title__icontains="submitted").exists())

    def test_rejected_proposal_can_be_reopened_as_draft(self):
        p = self._proposal(status=InfrastructureProposal.Status.REJECTED)
        self.login(self.planner)
        self.client.post(reverse("planning:planner_infrastructure_edit", args=[p.pk]), self._payload(action_type="draft"))
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.DRAFT)

    def test_owner_cannot_edit_submitted_proposal(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.planner)
        resp = self.client.post(reverse("planning:planner_infrastructure_edit", args=[p.pk]), self._payload())
        self.assertRedirects(resp, reverse("planning:planner_infrastructure_detail", args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.title, "Ring Road Upgrade")

    def test_other_planner_cannot_edit(self):
        p = self._proposal()
        self.login(self.other_planner)
        resp = self.client.post(reverse("planning:planner_infrastructure_edit", args=[p.pk]), self._payload())
        self.assertEqual(resp.status_code, 403)
        p.refresh_from_db()
        self.assertEqual(p.title, "Ring Road Upgrade")

    def test_viewer_cannot_edit(self):
        p = self._proposal()
        self.login(self.viewer)
        self.assertEqual(self.client.get(reverse("planning:planner_infrastructure_edit", args=[p.pk])).status_code, 403)

    def test_admin_can_edit_submitted_but_not_completed(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse("planning:planner_infrastructure_edit", args=[p.pk])).status_code, 200)
        p.status = InfrastructureProposal.Status.COMPLETED
        p.save()
        resp = self.client.get(reverse("planning:planner_infrastructure_edit", args=[p.pk]))
        self.assertRedirects(resp, reverse("planning:planner_infrastructure_detail", args=[p.pk]))

    def test_detail_shows_edit_button_only_when_allowed(self):
        p = self._proposal()
        url = reverse("planning:planner_infrastructure_detail", args=[p.pk])
        edit_url = reverse("planning:planner_infrastructure_edit", args=[p.pk])
        self.login(self.planner)
        self.assertContains(self.client.get(url), edit_url)
        self.client.logout()
        self.login(self.other_planner)
        self.assertNotContains(self.client.get(url), edit_url)

    # ---- admin review ----
    def test_admin_approves_submitted_and_author_is_notified(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.admin)
        resp = self.client.post(
            reverse("planning:admin_infrastructure_status", args=[p.pk]),
            {"status": InfrastructureProposal.Status.APPROVED, "comments": "Looks good"},
        )
        self.assertEqual(resp.status_code, 302)
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.APPROVED)
        self.assertTrue(Notification.objects.filter(recipient=self.planner).exists())

    def test_rejection_requires_reason(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.admin)
        self.client.post(reverse("planning:admin_infrastructure_status", args=[p.pk]),
                         {"status": InfrastructureProposal.Status.REJECTED, "comments": ""})
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.SUBMITTED)
        self.client.post(reverse("planning:admin_infrastructure_status", args=[p.pk]),
                         {"status": InfrastructureProposal.Status.REJECTED, "comments": "Over budget"})
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.REJECTED)

    def test_invalid_transition_is_blocked(self):
        p = self._proposal(status=InfrastructureProposal.Status.DRAFT)
        self.login(self.admin)
        self.client.post(reverse("planning:admin_infrastructure_status", args=[p.pk]),
                         {"status": InfrastructureProposal.Status.COMPLETED})
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.DRAFT)

    def test_full_approval_to_completion_path(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.admin)
        url = reverse("planning:admin_infrastructure_status", args=[p.pk])
        for status in ("APPROVED", "IN_PROGRESS", "COMPLETED"):
            self.client.post(url, {"status": status})
            p.refresh_from_db()
            self.assertEqual(p.status, status)

    def test_planner_cannot_use_admin_review_endpoint(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.planner)
        resp = self.client.post(reverse("planning:admin_infrastructure_status", args=[p.pk]),
                                {"status": InfrastructureProposal.Status.APPROVED})
        self.assertEqual(resp.status_code, 403)
        p.refresh_from_db()
        self.assertEqual(p.status, InfrastructureProposal.Status.SUBMITTED)

    def test_review_endpoint_rejects_get(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse("planning:admin_infrastructure_status", args=[p.pk])).status_code, 405)

    def test_review_panel_only_visible_to_admin(self):
        p = self._proposal(status=InfrastructureProposal.Status.SUBMITTED)
        url = reverse("planning:planner_infrastructure_detail", args=[p.pk])
        self.login(self.admin)
        self.assertContains(self.client.get(url), "Administrative Review")
        self.client.logout()
        self.login(self.planner)
        self.assertNotContains(self.client.get(url), "Administrative Review")


class SustainabilityWorkflowTests(_Base):
    def _initiative(self, status=SustainabilityInitiative.Status.PROPOSED, owner=None):
        return SustainabilityInitiative.objects.create(
            title="Solar Canopies",
            city=self.city,
            focus_area=SustainabilityInitiative.FocusArea.RENEWABLE_ENERGY,
            description="Rooftop solar on municipal buildings",
            targets="15 MW",
            expected_benefits="Lower emissions",
            status=status,
            created_by=owner or self.planner,
        )

    def _payload(self, **extra):
        data = {
            "title": "Solar Canopies Phase 2",
            "city": self.city.pk,
            "project": "",
            "focus_area": SustainabilityInitiative.FocusArea.RENEWABLE_ENERGY,
            "targets": "25 MW",
            "expected_benefits": "Lower emissions",
            "description": "Expanded rooftop solar",
        }
        data.update(extra)
        return data

    def test_owner_can_edit_proposed(self):
        i = self._initiative()
        self.login(self.planner)
        resp = self.client.post(reverse("planning:planner_sustainability_edit", args=[i.pk]), self._payload())
        self.assertRedirects(resp, reverse("planning:planner_sustainability_detail", args=[i.pk]))
        i.refresh_from_db()
        self.assertEqual(i.title, "Solar Canopies Phase 2")
        self.assertEqual(i.targets, "25 MW")
        self.assertTrue(AuditLog.objects.filter(action_type=AuditLog.ActionType.SUSTAIN_UPDATE).exists())

    def test_owner_cannot_edit_active_initiative(self):
        i = self._initiative(status=SustainabilityInitiative.Status.ACTIVE)
        self.login(self.planner)
        self.client.post(reverse("planning:planner_sustainability_edit", args=[i.pk]), self._payload())
        i.refresh_from_db()
        self.assertEqual(i.title, "Solar Canopies")

    def test_other_planner_cannot_edit(self):
        i = self._initiative()
        self.login(self.other_planner)
        resp = self.client.post(reverse("planning:planner_sustainability_edit", args=[i.pk]), self._payload())
        self.assertEqual(resp.status_code, 403)

    def test_author_submits_for_review_and_admins_notified(self):
        i = self._initiative()
        self.login(self.planner)
        self.client.post(reverse("planning:sustainability_status_update", args=[i.pk]),
                         {"status": SustainabilityInitiative.Status.UNDER_REVIEW})
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.UNDER_REVIEW)
        self.assertTrue(Notification.objects.filter(recipient=self.admin).exists())

    def test_author_cannot_self_activate(self):
        i = self._initiative(status=SustainabilityInitiative.Status.UNDER_REVIEW)
        self.login(self.planner)
        self.client.post(reverse("planning:sustainability_status_update", args=[i.pk]),
                         {"status": SustainabilityInitiative.Status.ACTIVE})
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.UNDER_REVIEW)

    def test_other_planner_cannot_change_status(self):
        i = self._initiative()
        self.login(self.other_planner)
        resp = self.client.post(reverse("planning:sustainability_status_update", args=[i.pk]),
                                {"status": SustainabilityInitiative.Status.UNDER_REVIEW})
        self.assertEqual(resp.status_code, 403)

    def test_admin_activation_publishes_to_public_viewer_page(self):
        i = self._initiative(status=SustainabilityInitiative.Status.UNDER_REVIEW)
        public_url = reverse("planning:viewer_sustainability")

        # Not visible to the public viewer role while under review
        self.login(self.viewer)
        self.assertNotContains(self.client.get(public_url), "Solar Canopies")
        self.client.logout()

        self.login(self.admin)
        self.client.post(reverse("planning:sustainability_status_update", args=[i.pk]),
                         {"status": SustainabilityInitiative.Status.ACTIVE})
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.ACTIVE)
        self.client.logout()

        self.login(self.viewer)
        self.assertContains(self.client.get(public_url), "Solar Canopies")
        self.assertTrue(Notification.objects.filter(recipient=self.planner).exists())

    def test_admin_full_lifecycle_and_invalid_transition(self):
        i = self._initiative(status=SustainabilityInitiative.Status.ACTIVE)
        self.login(self.admin)
        url = reverse("planning:sustainability_status_update", args=[i.pk])
        self.client.post(url, {"status": SustainabilityInitiative.Status.PROPOSED})  # invalid from ACTIVE
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.ACTIVE)
        self.client.post(url, {"status": SustainabilityInitiative.Status.ACHIEVED})
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.ACHIEVED)
        # Achieved is terminal
        self.client.post(url, {"status": SustainabilityInitiative.Status.DEFERRED})
        i.refresh_from_db()
        self.assertEqual(i.status, SustainabilityInitiative.Status.ACHIEVED)

    def test_status_endpoint_rejects_get(self):
        i = self._initiative()
        self.login(self.planner)
        self.assertEqual(self.client.get(reverse("planning:sustainability_status_update", args=[i.pk])).status_code, 405)

    def test_viewer_cannot_change_status(self):
        i = self._initiative()
        self.login(self.viewer)
        resp = self.client.post(reverse("planning:sustainability_status_update", args=[i.pk]),
                                {"status": SustainabilityInitiative.Status.UNDER_REVIEW})
        self.assertEqual(resp.status_code, 403)
