"""
UrbanVerse - Centralized Role-Based Navigation Configuration
Phase 4: Admin Sidebar Routes, Submenu Tab Routing, and Municipal Navigation.
"""

from dataclasses import dataclass, field
from typing import List, Optional
from django.urls import reverse, NoReverseMatch


@dataclass
class NavSubItem:
    title: str
    url_name: str
    slug: str
    url_kwargs: dict = field(default_factory=dict)
    query_params: str = ""

    def get_url(self) -> str:
        try:
            url = reverse(self.url_name, kwargs=self.url_kwargs)
            if self.query_params:
                url = f"{url}?{self.query_params}"
            return url
        except NoReverseMatch:
            return "#"


@dataclass
class NavItem:
    id: str
    title: str
    icon: str
    url_name: str
    url_kwargs: dict = field(default_factory=dict)
    subitems: List[NavSubItem] = field(default_factory=list)
    badge: Optional[str] = None
    badge_class: str = "bg-secondary"
    lucide_icon: str = ""

    def get_url(self) -> str:
        try:
            return reverse(self.url_name, kwargs=self.url_kwargs)
        except NoReverseMatch:
            return "#"


# ==============================================================================
# EXACT SPECIFICATIONS FOR EACH ROLE'S SIDEBAR
# ==============================================================================

# ADMIN SIDEBAR: Exactly 8 Dedicated Administration Modules
# 1. Dashboard
# 2. User Management
# 3. City Management
# 4. Department Management
# 5. Project Management
# 6. AI Monitoring
# 7. Reports & Analytics
# 8. Audit & Security
ADMIN_NAV: List[NavItem] = [
    NavItem(
        id="dashboard",
        title="Dashboard",
        icon="bi-speedometer2",
        lucide_icon="layout-dashboard",
        url_name="accounts:admin_dashboard",
    ),
    NavItem(
        id="users",
        title="User Management",
        icon="bi-people",
        lucide_icon="users",
        url_name="accounts:user_list",
    ),
    NavItem(
        id="cities",
        title="City Management",
        icon="bi-buildings",
        lucide_icon="building-2",
        url_name="core:city_list",
    ),
    NavItem(
        id="departments",
        title="Department Management",
        icon="bi-diagram-3",
        lucide_icon="network",
        url_name="core:department_list",
    ),
    NavItem(
        id="projects",
        title="Project Management",
        icon="bi-folder2-open",
        lucide_icon="folder-kanban",
        url_name="planning:admin_project_list",
    ),
    NavItem(
        id="ai_monitoring",
        title="AI Monitoring",
        icon="bi-cpu",
        lucide_icon="cpu",
        url_name="ai_engine:admin_monitoring",
    ),
    NavItem(
        id="reports",
        title="Reports & Analytics",
        icon="bi-file-earmark-bar-graph",
        lucide_icon="bar-chart-3",
        url_name="reports:admin_reports",
    ),
    NavItem(
        id="audit_logs",
        title="Audit & Security",
        icon="bi-shield-check",
        lucide_icon="shield-check",
        url_name="core:audit_log_list",
    ),
]

# GOVERNMENT PLANNER SIDEBAR: Exactly 8 Buttons
PLANNER_NAV: List[NavItem] = [
    NavItem(id="dashboard", title="Dashboard", icon="bi-speedometer2", lucide_icon="layout-dashboard", url_name="accounts:planner_dashboard"),
    NavItem(id="city_planning", title="City Planning", icon="bi-map", lucide_icon="map", url_name="planning:planner_city_planning"),
    NavItem(id="my_projects", title="My Projects", icon="bi-kanban", lucide_icon="kanban", url_name="planning:planner_my_projects"),
    NavItem(id="all_projects", title="All Projects", icon="bi-collection", lucide_icon="folder-open", url_name="planning:planner_all_projects"),
    NavItem(id="infrastructure_planning", title="Infrastructure Planning", icon="bi-cone-striped", lucide_icon="hard-hat", url_name="planning:planner_infrastructure"),
    NavItem(id="ai_planning_assistant", title="AI Planning Assistant", icon="bi-robot", lucide_icon="bot", url_name="ai_engine:planner_ai_assistant"),
    NavItem(id="sustainability", title="Sustainability", icon="bi-tree", lucide_icon="leaf", url_name="planning:planner_sustainability"),
    NavItem(id="reports", title="Reports", icon="bi-file-earmark-bar-graph", lucide_icon="file-bar-chart", url_name="reports:planner_reports"),
]

# URBAN ANALYST SIDEBAR: Exactly 8 Buttons
ANALYST_NAV: List[NavItem] = [
    NavItem(id="dashboard", title="Dashboard", icon="bi-speedometer2", lucide_icon="layout-dashboard", url_name="accounts:analyst_dashboard"),
    NavItem(id="dataset_management", title="Dataset Management", icon="bi-database", lucide_icon="database", url_name="datahub:dataset_list"),
    NavItem(id="data_validation", title="Data Validation", icon="bi-check2-circle", lucide_icon="check-circle", url_name="datahub:validation_list"),
    NavItem(id="urban_analytics", title="Urban Analytics", icon="bi-graph-up-arrow", lucide_icon="trending-up", url_name="analytics:urban_analytics"),
    NavItem(id="ai_data_insights", title="AI Data Insights", icon="bi-lightbulb", lucide_icon="sparkles", url_name="ai_engine:analyst_ai_insights"),
    NavItem(id="visualization", title="Visualization", icon="bi-pie-chart", lucide_icon="pie-chart", url_name="analytics:visualization"),
    NavItem(id="sustainability_analytics", title="Sustainability Analytics", icon="bi-activity", lucide_icon="activity", url_name="analytics:sustainability_analytics"),
    NavItem(id="reports", title="Reports", icon="bi-file-earmark-bar-graph", lucide_icon="file-bar-chart", url_name="reports:analyst_reports"),
]

# VIEWER SIDEBAR: Exactly 6 Buttons
VIEWER_NAV: List[NavItem] = [
    NavItem(id="dashboard", title="Dashboard", icon="bi-speedometer2", lucide_icon="layout-dashboard", url_name="accounts:viewer_dashboard"),
    NavItem(id="city_projects", title="City Projects", icon="bi-briefcase", lucide_icon="briefcase", url_name="planning:viewer_project_list"),
    NavItem(id="urban_analytics", title="Urban Analytics", icon="bi-bar-chart", lucide_icon="bar-chart-2", url_name="analytics:viewer_analytics"),
    NavItem(id="sustainability", title="Sustainability", icon="bi-globe-americas", lucide_icon="globe", url_name="planning:viewer_sustainability"),
    NavItem(id="ai_recommendations", title="AI Recommendations", icon="bi-stars", lucide_icon="sparkles", url_name="ai_engine:viewer_recommendations"),
    NavItem(id="reports", title="Reports", icon="bi-journal-text", lucide_icon="file-text", url_name="reports:viewer_reports"),
]


def get_navigation_for_user(user, current_path: str = "") -> List[dict]:
    """
    Returns list of navigation dicts for templates based on the user's role.
    Computes active link states using best-match longest-prefix resolution to guarantee
    exactly one navigation item is active at a time.
    """
    if not user or not user.is_authenticated:
        return []

    role = getattr(user, "role", "VIEWER")

    if role == "ADMIN":
        raw_items = ADMIN_NAV
    elif role == "PLANNER":
        raw_items = PLANNER_NAV
    elif role == "ANALYST":
        raw_items = ANALYST_NAV
    else:
        raw_items = VIEWER_NAV

    # Strip query parameters and trailing slashes for robust path comparison
    clean_current = current_path.split("?")[0].rstrip("/") if current_path else ""

    # Phase 1: Determine the single best-matching nav item (longest prefix / exact match)
    best_matching_id = None
    best_match_len = -1
    active_subitem_slug = None

    for item in raw_items:
        resolved_url = item.get_url()
        resolved_path = resolved_url.split("?")[0].rstrip("/") if resolved_url else ""

        if not resolved_path or resolved_path in ("#", ""):
            continue

        # Check subitems first for exact matches
        for sub in item.subitems:
            sub_url = sub.get_url()
            sub_path = sub_url.split("?")[0].rstrip("/") if sub_url else ""
            if sub_path and (clean_current == sub_path or clean_current.startswith(sub_path + "/")):
                match_len = len(sub_path)
                if match_len > best_match_len:
                    best_match_len = match_len
                    best_matching_id = item.id
                    active_subitem_slug = sub.slug

        # Check main item exact match
        if clean_current == resolved_path:
            match_len = len(resolved_path) + 1000  # High bonus for exact main item match
            if match_len > best_match_len:
                best_match_len = match_len
                best_matching_id = item.id
                active_subitem_slug = None
        # Check main item prefix match (e.g. /datahub/upload/ matching /datahub)
        elif clean_current.startswith(resolved_path + "/"):
            match_len = len(resolved_path)
            if match_len > best_match_len:
                best_match_len = match_len
                best_matching_id = item.id
                active_subitem_slug = None

    # Phase 2: Build navigation dicts with exactly one active item
    processed_nav = []
    for item in raw_items:
        resolved_url = item.get_url()
        is_item_active = (item.id == best_matching_id)

        processed_subitems = []
        has_active_subitem = False
        for sub in item.subitems:
            sub_active = is_item_active and (sub.slug == active_subitem_slug)
            if sub_active:
                has_active_subitem = True
            processed_subitems.append({
                "title": sub.title,
                "url": sub.get_url(),
                "slug": sub.slug,
                "is_active": sub_active,
            })

        processed_nav.append({
            "id": item.id,
            "title": item.title,
            "icon": item.icon,
            "lucide_icon": getattr(item, "lucide_icon", "") or "circle",
            "url": resolved_url,
            "is_active": is_item_active,
            "subitems": processed_subitems,
            "has_subitems": len(processed_subitems) > 0,
            "has_active_subitem": has_active_subitem,
            "badge": item.badge,
            "badge_class": item.badge_class,
        })

    return processed_nav
