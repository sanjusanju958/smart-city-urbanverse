# UrbanVerse – Generative AI–Powered Smart City Planning Platform

UrbanVerse is an enterprise-grade, generative AI–powered platform designed for smart city planning, urban analytics, zoning optimization, infrastructure lifecycle management, and citizen transparency.

---

## 🌟 Premium 3D Landing Page & Role Workspaces (`landing-page` branch)

The `landing-page` branch provides a high-performance, responsive landing page featuring real-time procedural 3D graphics, smooth scroll-driven animations, vanilla 3D perspective mouse tilt, and dedicated role workspaces.

### Tech Stack Highlights:
- **Backend**: Django 5 (Python), Django server-rendered templates, SQLite database (`db.sqlite3`).
- **Frontend Architecture**: Plain semantic HTML5, 100% hand-crafted Vanilla CSS (CSS custom properties/tokens, Flexbox, Grid, zero Tailwind, zero Bootstrap), and Vanilla JavaScript (ES modules).
- **3D Graphics Engine**: Locally vendored, pinned **Three.js (v0.160.0)** resolved via `<script type="importmap">`. Features a stylized procedural glass skyscraper island (`MeshPhysicalMaterial`), rotating 3-blade wind turbines, a closed-loop elevated monorail with animated train (`CatmullRomCurve3`), a central floating AI chip with glowing neon rings, floating particles, and six 3D-to-2D projected glass HTML labels connected by dynamic SVG bezier splines.
- **Animation & Interactivity**: GSAP + ScrollTrigger (word-by-word headline reveal, entrance staggered choreography, CTA skyline parallax), viewport-triggered numeric count-up animations (`static/js/countup.js`), and smooth 3D perspective tilt with moving glare highlight (`static/js/tilt.js`).
- **Authentication & RBAC**: Custom User model using `email` as `USERNAME_FIELD` (`ADMIN`, `PLANNER`, `ANALYST`, `VIEWER`).
- **Public Open Access**: Public Viewer workspace is accessible without logging in at `/workspace/viewer/` for civic transparency. Other workspaces (`/workspace/admin/`, `/workspace/planner/`, `/workspace/analyst/`) require authenticated login with role enforcement and safe redirection.

### Quickstart Guide:

1. **Fastest 1-Click Launch (Windows/macOS/Linux)**:
   - On Windows: Double-click `run.bat` (or run `.\run.bat` in terminal).
   - On Linux/macOS: Run `./run.sh`.
   *(This automatically creates the virtualenv, installs requirements, and launches the server).*

2. **Or Manual 3-Step Setup**:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate          # On Windows (or 'source venv/bin/activate' on macOS/Linux)
   pip install -r requirements.txt
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.
   *(The database is pre-seeded with all demo users, smart cities, and projects out of the box).*

> [!WARNING]
> **DEVELOPMENT PASSWORDS NOTICE**:
> The demo accounts and prefilled credentials below are strictly intended for local development, demonstration, and automated test environments. In production environments, passwords must be replaced with strong secrets, and `DEBUG=False` with secure environment variables.

### Demo User Accounts:
| Role | Email Address | Password (Development Only) | Default Workspace |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin@urbanverse.local` | `AdminPass2026!` | `/workspace/admin/` |
| **Government Planner** | `planner@urbanverse.local` | `PlannerPass2026!` | `/workspace/planner/` |
| **Urban Analyst** | `analyst@urbanverse.local` | `AnalystPass2026!` | `/workspace/analyst/` |
| **Public Viewer** | `viewer@urbanverse.local` | `ViewerPass2026!` | `/workspace/viewer/` *(Open to all without login)* |

### Automated Test Suite:
Run the comprehensive test suite verifying landing page components, authentication, RBAC boundaries, public viewer access, and vendored asset integrity:
```bash
python manage.py test core.tests_landing
```

---

## Complete Multi-Phase Enterprise Overview (Phases 1–9)

This repository also incorporates the complete implementation across all nine development phases:
- **Phase 1: Project Foundation & Security Hardening**: Modular Django monolith architecture, custom user authentication model with role designations, least-privilege MySQL 8.0 configuration, shared responsive layouts, and health monitoring.
- **Phase 2: Authentication, RBAC & User Management**: Enterprise sign-in supporting Username or Email, centralized role-based redirection, server-side access control decorators/mixins, administrator user roster and account provisioning, self-service password updates, and session security.
- **Phase 3: Role-Based Application Shell & Navigation**: Common topbar across all roles (Profile, Notifications, Logout), strict role-specific sidebars (Admin 8 buttons with Project Overview subitems, Planner 8 buttons, Analyst 8 buttons, Viewer 6 buttons), dynamic active state detection, mobile-responsive collapsible sidebar, and server-protected module placeholders.
- **Phase 4: Complete Admin Module Development**: Real-time Admin Dashboard with live MySQL aggregations and Chart.js visualizations, Municipal Cities Management (CRUD, activation toggle, spatial area validation), Department Management (CRUD, code sanitization, personnel assignment), Administrative Project Overview & Lifecycle Workflow (7 tabs, creation, review console with mandatory rejection feedback, milestones, immutable history), AI Model Monitoring (telemetry, token tracking, latency, proposed Groq LLM registry), Administrative Reports & CSV Data Export engine (projects, cities, departments, users, budget), System Audit Trail, and live In-App Notifications.
- **Phase 5: Complete Government Planner Module Development**: Full implementation of the Government Planner ecosystem across 8 dedicated navigation destinations: Live Planner Dashboard with 8 personal KPIs and Chart.js telemetry; City Planning directory and proposal authoring; My Projects workspace with draft/rejected proposal editing, resubmission workflows, and milestone tracking; All Projects catalog with strict draft privacy isolation; Infrastructure Planning across 8 engineering domains; AI Planning Assistant preparation workbench with Groq LLM integration and proposal transfer; Sustainability & Climate Resilience catalog across 8 ecological focus areas; and Planner Portfolio Reports with filtered aggregations and CSV data export engine.
- **Phase 6: Complete Urban Analyst Module Development**: Comprehensive data engineering and analytics workbench across 8 main navigation destinations: Live Analyst Dashboard with real-time dataset KPIs, quality score averages, and Chart.js category distributions; Dataset Management (`datahub`) with multi-format ingestion (.csv, .xlsx), security scanning (size limits, extension checks, path traversal defense), and 50-row memory-safe data preview; Automated Data Quality Validation engine computing mathematical quality scores (0-100%), detecting duplicate rows, missing values, and coordinate bounds; Non-Destructive Data Cleaning creating immutable versions in `media/datasets/versions/` without altering raw files; Urban Analytics Engine (`analytics`) computing empirical indicators across 7 domains (Transportation, Population, Environment, Water, Waste, Energy, Sustainability); Interactive Visualizations with Chart.js; Sustainability Analytics module; AI Data Insights console synthesizing statistical findings, anomalies, and policy suggestions; and Analyst Reports Center with dynamic CSV exports for datasets, validation reports, analytics runs, and AI insights.
- **Phase 7: Complete Public Viewer Module Development**: Citizen transparency and open governance portal across 6 main navigation destinations: Smart City Transparency Dashboard with civic KPIs; City Projects catalog strictly filtering to authorized public statuses (Approved, In Progress, Completed) while hiding private drafts, internal review notes, and admin rejection feedback; Public Project Details showing public milestones and completion progress; Public Sustainability & Climate Resilience catalog showcasing active and achieved ecological initiatives; Public Urban Analytics portal displaying approved civic indicator runs; Public AI Recommendations featuring community insights; and Public Reports repository with direct PDF/document file downloads.
- **Phase 8: Generative AI Integration using Groq**: Full multi-role generative AI integration powered by the official Groq Python SDK and LPU inference (`llama-3.3-70b-versatile`). Features an isolated service layer (`ai_engine/services/`) including `GroqClientService` (with timeouts, retries, and error categorization), `AIPromptBuilder` (sanitization against XSS, control char stripping, 2000-char capping), `AIResponseParser` (validating structured 10-section JSON output and automated repairs), and `AIOrchestrator` (coordinating role boundaries, telemetry audit logging, and deterministic fallback recovery). Enables Government Planners to generate complete 10-section municipal proposals with one-click transfer into formal drafts, Urban Analysts to synthesize empirical data diagnostics from aggregated summaries, Public Viewers to explore authorized civic recommendations, and Administrators to monitor real-time token consumption, latency, error breakdown, and role distributions.
- **Phase 9: Final System Integration, Security, Performance & Deployment Readiness**: End-to-end integration across all seven applications, complete project approval lifecycle verification, non-destructive data engineering and analytics pipeline, full 4-role RBAC security matrix, production settings audit, query optimization, and deployment readiness checklists.

---

## Workflow Additions (gap-fill release)

| Area | New capability | Route(s) |
| :--- | :--- | :--- |
| Infrastructure | Edit proposals (author while Draft/Rejected; admin until Completed); re-submit; admin review (Approve / Reject with reason / In Progress / Completed) with notifications | `planning/infrastructure/<id>/edit/`, `.../status/` |
| Sustainability | Edit initiatives; author submits for review; admin activates / defers / marks achieved (only Active & Achieved show on the public portal) | `planning/sustainability/<id>/edit/`, `.../status/` |
| Reports | Publish reports (PDF/CSV/XLSX, 25 MB cap), make public/private, delete, staff download | `reports/publish/`, `reports/published/` |
| Analytics | Publish / withdraw analytics runs and AI insights for the public portal | `analytics/runs/<id>/toggle-publish/`, `analytics/insights/<id>/toggle-publish/` |
| Data Hub | Role-protected download of cleaned dataset versions (replaces direct `/media/` links) | `datahub/<id>/versions/<vid>/download/` |
| Accounts | Self-service profile editing (name, email) | `accounts/profile/edit/` |
| Milestones | Edit and delete project milestones (owner or admin) | `planning/projects/<id>/milestones/<mid>/edit/`, `.../delete/` |
| Data Hub | Edit dataset metadata (file stays immutable) | `datahub/<id>/edit/` |

Also: added migration `core/0004` to sync `AuditLog.action_type` choices, and refreshed 5 tests that pre-dated the current sidebar/login/logout design.
Run the new suites with `python manage.py test planning.tests_workflows reports.tests_publishing analytics.tests_publish datahub.tests_versions accounts.tests_profile`.

---

## 1. Technology Stack

- **Backend Framework**: Python 3.11.9, Django 5.2.19 LTS
- **Generative AI Provider**: Groq API via Official Python SDK (`groq==0.37.1`), default model `llama-3.3-70b-versatile`
- **Data Engineering & Science**: Pandas 2.3.3, NumPy 2.4.6, openpyxl 3.1.5
- **Database**: MySQL 8.0 Community Server (Character set: `utf8mb4`, Collation: `utf8mb4_unicode_ci`, strict SQL mode)
- **Frontend / UI**: Django Server-Rendered Templates, HTML5, CSS3, JavaScript, Bootstrap 5.3.3, Bootstrap Icons, Chart.js, Inter typography
- **Configuration & Environment**: `python-dotenv`
- **Database Driver**: `mysqlclient` 2.2.8

---

## 2. Project Architecture & Modular Monolith

UrbanVerse is engineered as a clean, single, modular Django monolith:

```text
UrbanVerse/
├── config/                  # Core project configuration (settings, urls, wsgi, asgi)
├── accounts/                # Custom User model, RBAC permissions, forms, services & auth
│   ├── forms.py             # LoginForm, AdminUserCreationForm, AdminUserEditForm, PasswordChange
│   ├── permissions.py       # Server-side decorators: @admin_required, @planner_required, etc.
│   ├── services.py          # Centralized role routing & safe next-parameter redirect service
│   ├── models.py            # User (AbstractUser) with Roles (Admin, Planner, Analyst, Viewer)
│   ├── views.py             # Login, logout, role dashboards, user CRUD, password management, profile
│   ├── urls.py              # Account endpoints and namespaces
│   ├── admin.py             # Role-aware Django admin registration
│   └── tests.py             # Comprehensive 40-test authentication suite
├── core/                    # Shared utilities, health monitoring, centralized navigation, topbar targets
│   ├── navigation.py        # Centralized role-based sidebar definitions (Admin, Planner, Analyst, Viewer)
│   ├── context_processors.py# Injects dynamic sidebar_nav, unread counts, and notifications into templates
│   ├── views.py             # Health check, home view, notifications, module placeholders
│   ├── urls.py              # Core namespaced endpoints
│   ├── tests.py             # Shell and navigation tests
│   └── tests_integration.py # Comprehensive Phase 9 end-to-end multi-app system integration suite
├── planning/                # Urban planning, municipal proposals, milestones, infrastructure & sustainability
├── datahub/                 # Datasets, multi-format ingestion, automated validation & non-destructive cleaning
├── analytics/               # Multi-domain urban analytics, Chart.js visualizations, and domain modeling
├── ai_engine/               # Centralized Groq generative AI client, prompt engineering, response parser, orchestrator
│   ├── services/
│   │   ├── groq_client.py   # GroqClientService wrapper with SDK, timeouts, retries, and error categorization
│   │   ├── prompt_builder.py# AIPromptBuilder with input sanitization, 10-section JSON prompts, PII protection
│   │   ├── response_parser.py# AIResponseParser with code fence extraction, 10-section schema validation & repair
│   │   └── ai_orchestrator.py# Central coordinator managing role boundaries, telemetry, and fallbacks
│   ├── models.py            # AIInteraction telemetry model (tokens, latency, error categories, role auditing)
│   ├── views.py             # Planner Assistant, Analyst Insights, Viewer Recommendations, Admin Monitoring
│   ├── urls.py              # Namespaced AI endpoints
│   └── tests.py             # Comprehensive 29-test Groq client, parser, orchestrator & view test suite
├── reports/                 # Multi-role reporting hubs, aggregations, and dynamic CSV data export engines
├── templates/               # Shared Bootstrap 5 templates
│   ├── base.html            # Public / foundational base layout
│   ├── layouts/
│   │   ├── dashboard_base.html # Master dashboard shell with responsive sidebar & sticky topbar
│   │   └── auth_base.html      # Reusable authentication card layout
│   ├── components/
│   │   ├── topbar.html         # Common topbar (Profile, Notifications, Logout)
│   │   ├── sidebar.html        # Dynamic role-specific sidebar with collapsible submenus
│   │   ├── breadcrumbs.html    # Breadcrumb trail component
│   │   ├── notifications.html  # Topbar notifications dropdown widget
│   │   └── profile_menu.html   # User identity dropdown menu
│   ├── admin/               # Admin dashboard and user management templates
│   ├── planner/             # Government Planner dashboard and workspace templates
│   ├── analyst/             # Urban Analyst dashboard and datahub templates
│   ├── viewer/              # Public Viewer transparency portal templates
│   ├── ai_engine/           # Planner Assistant, Analyst Insights, and Admin Monitoring templates
│   └── reports/             # Multi-role reporting templates
├── static/                  # Static assets (CSS, JavaScript, Icons)
├── media/                   # User-uploaded media and versioned datasets
├── .env                     # Local environment secrets (strictly excluded from Git)
├── .env.example             # Environment template with placeholders
├── requirements.txt         # Clean, pinned Python dependencies
├── README.md                # Project documentation and deployment guide
└── manage.py                # Django management script
```

---

## 3. Role-Based Navigation Matrix

### Common Topbar (Shared across all 4 roles)
- **Profile**: Opens authenticated user's profile (`/accounts/profile/`).
- **Notifications**: Interactive dropdown panel with recent alerts & link to Notifications Center (`/core/notifications/`).
- **Logout**: Secure CSRF-protected POST action destroying the authenticated session.
- **Identity Display**: Shows user's name and role badge (e.g. `Government Planner`).

### Role Sidebar Specifications

| Role | Total Buttons | Main Navigation Items | Internal Submenus |
|---|---|---|---|
| **ADMIN** | **8** | 1. Dashboard<br>2. Users<br>3. Cities<br>4. Project Overview<br>5. Department Management<br>6. AI Monitoring<br>7. Reports<br>8. Audit Logs | **Project Overview** expandable submenu:<br>&bull; All Projects<br>&bull; Create Project<br>&bull; Pending Approval<br>&bull; Approved Projects<br>&bull; In Progress<br>&bull; Completed Projects<br>&bull; Rejected / On Hold |
| **PLANNER** | **8** | 1. Dashboard<br>2. City Planning<br>3. My Projects<br>4. All Projects<br>5. Infrastructure Planning<br>6. AI Planning Assistant<br>7. Sustainability<br>8. Reports | None |
| **ANALYST** | **8** | 1. Dashboard<br>2. Dataset Management<br>3. Data Validation<br>4. Urban Analytics<br>5. AI Data Insights<br>6. Visualization<br>7. Sustainability Analytics<br>8. Reports | None |
| **VIEWER** | **6** | 1. Dashboard<br>2. City Projects<br>3. Urban Analytics<br>4. Sustainability<br>5. AI Recommendations<br>6. Reports | None (Read-only transparency) |

---

## 4. Generative AI Architecture (Groq LPU Engine)

UrbanVerse integrates Groq's high-speed LPU inference engine with strict architectural boundaries:

1. **Centralized Client Wrapper (`GroqClientService`)**:
   - Uses the official `groq.Groq` SDK.
   - Configured via environment variables (`GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_TIMEOUT_SECONDS`, `GROQ_MAX_RETRIES`).
   - Categorizes errors into `AUTH_ERROR`, `RATE_LIMIT`, `TIMEOUT`, `API_ERROR`, `CONFIG_ERROR`.
   - Never exposes API keys or raw credentials in responses, templates, or logs.

2. **Prompt Builder & Sanitization (`AIPromptBuilder`)**:
   - Strips malicious HTML tags and control characters to prevent XSS injection and prompt escaping.
   - Caps inputs to protect context window limits.
   - Restricts Urban Analysts to aggregate statistics and column schemas (strictly zero row-level PII).

3. **Response Validation & Repair (`AIResponseParser`)**:
   - Enforces structured JSON output. Strips Markdown fences (````json ... ````).
   - Validates that Planner proposals contain all 10 mandatory sections:
     1. `executive_summary`
     2. `existing_problem`
     3. `proposed_solution`
     4. `infrastructure_requirements`
     5. `environmental_impact`
     6. `estimated_timeline`
     7. `expected_outcomes`
     8. `risks_and_constraints`
     9. `sustainability_considerations`
     10. `recommended_next_steps`
   - Supplies deterministic fallback content for any missing keys to prevent broken interfaces.

4. **Telemetry & Audit Logging (`AIInteraction`)**:
   - Records prompt token count, completion token count, total tokens, latency in milliseconds, user role, and status.
   - Admin AI Monitoring console displays real-time KPI metrics, breakdown tables by module and role, and historical logs.

---

## 5. Quickstart Setup Guide

### Step 1: Navigate to Workspace
```bash
cd d:\Urbanverse
```

### Step 2: Set Up Virtual Environment (Recommended)
```bash
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Environment Configuration
Copy `.env.example` to `.env` and configure your settings:
```bash
cp .env.example .env
```
Ensure you set:
- `SECRET_KEY`: A cryptographically secure random string.
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`: Your MySQL 8.0 credentials (or `DB_ENGINE=sqlite` for SQLite local development).
- `GROQ_API_KEY`: Your Groq Cloud API key (e.g. `gsk_...`).

#### Fast & Easy API Key Configuration
UrbanVerse provides 3 effortless ways to update, validate, and hot-reload your Groq API key and model at any time:

1. **Interactive Web UI (Admin AI Monitoring)**:
   - Navigate to `/ai-engine/admin/monitoring/` as Administrator.
   - Use the **Groq API Key & Model Configuration** card to test, update, and switch models directly in the browser with live validation.
2. **Standalone CLI Script**:
   ```bash
   # Interactive prompt:
   python update_api_key.py

   # Check status and test connectivity:
   python update_api_key.py --check

   # Direct update:
   python update_api_key.py gsk_your_new_key_here --model llama-3.3-70b-versatile
   ```
3. **Django Management Command**:
   ```bash
   python manage.py update_api_key --check
   python manage.py update_api_key gsk_your_new_key_here
   # Or using the alias:
   python manage.py set_api_key
   ```

### Step 5: Database Migrations
```bash
python manage.py migrate
```

### Step 6: Automated Verification & Unit Test Suite
```bash
python manage.py check
python manage.py test --keepdb
```

### Step 7: Launch Development Server
```bash
python manage.py runserver 127.0.0.1:8000
```

---

## 6. Automated Test Coverage (161/161 Passing)

```text
Ran 161 tests in 4.678s

OK
Preserving test database for alias 'default'...
System check identified no issues (0 silenced).
```

- **Authentication & Security Tests (40 tests in `accounts`)**: Multi-identifier login (username or email), password validation, session expiration, safe redirection, RBAC decorators, POST logout, user CRUD, password changes, Admin dashboard live metrics, Planner dashboard isolated metrics, Analyst dashboard live KPIs with quality scores, Viewer transparency dashboard, and RBAC defense boundary tests.
- **Application Shell & Navigation Tests (11 tests in `core`)**: Verified exact navigation counts for all 4 roles, Project Overview submenu rendering, topbar utility links, user role badges, and active navigation state detection.
- **Phase 9 System Integration Tests (7 tests in `core/tests_integration.py`)**:
  - Full Municipal Project Approval Lifecycle (Proposal Inception -> Admin Review/Approval -> Milestone Tracking -> Public Transparency).
  - Complete Data Engineering & Analytics Pipeline (Upload -> Validation -> Non-destructive Cleaning Versioning -> Analytics -> Reports).
  - Groq Generative AI System Orchestration (Planner AI Proposal Generation -> Transfer to Proposal Draft -> Analyst AI Insights -> Admin Telemetry Auditing).
  - Full Role-Based Access Control Matrix (Admin, Planner, Analyst, Viewer route boundary isolation across 30+ endpoints).
- **Municipal Cities & Department Management Tests (8 tests in `core`)**: City CRUD, unique jurisdiction constraints, spatial area validation, operational status toggling, department code sanitization, personnel assignment, and RBAC enforcement.
- **Project Overview, Lifecycle & Approval Tests (25 tests in `planning`)**: Auto-generated project codes, budget and date validation, admin project creation, direct approval, formal approval workflow, mandatory rejection feedback enforcement, milestones tracking, immutable lifecycle history, planner proposal draft saving vs review submission, private draft privacy isolation, project editing permissions, rejected project resubmission workflows, infrastructure proposal lifecycle, sustainability initiative tracking, planner milestone management, Public Viewer project catalog status isolation (APPROVED, IN_PROGRESS, COMPLETED only), Public Viewer project detail milestone visibility with zero internal reviewer feedback exposed, 404 enforcement on draft/rejected projects, and Public Viewer sustainability focus area filtering.
- **Data Hub Ingestion & Quality Validation Tests (10 tests in `datahub`)**: File validation (CSV, XLSX with PK zip magic bytes, rejecting .exe, 25MB file size limit), path traversal security, automated schema profiling and column type detection, mathematical quality score computation (0-100%), missing value and duplicate row identification, non-destructive cleaning service (preserving raw source file and generating version file in `media/datasets/versions/`), 50-row memory-safe preview capping, dataset deletion, and Analyst RBAC isolation.
- **Urban Analytics & Visualizations Tests (8 tests in `analytics`)**: Multi-domain computations (Transportation traffic flow, speed, and congestion index; Environmental air quality; Energy grid analysis), schema validation and graceful missing column handling, interactive Chart.js visualization data formatting, public indicator filtering (`is_published=True` isolation), and deterministic AI data insight generation.
- **AI Engine & Groq SDK Integration Tests (29 tests in `ai_engine`)**: Client wrapper initialization, `is_groq_configured` checking, unconfigured key fallback, mocked Groq API completions, API timeout handling (`APITimeoutError`), rate limit handling (`RateLimitError`), authentication failure handling (`AuthenticationError`), input sanitization (XSS stripping, control char removal, 2000-char capping), 10-section JSON schema validation and repair, markdown code fence parsing, fallback on invalid JSON, AIOrchestrator coordination and telemetry logging, AJAX and form proposal generation in Planner Assistant, 10 generative capabilities rendering, Analyst AI insights post synthesis, Public Viewer recommendation privacy isolation, Admin AI monitoring breakdown tables (Requests by Module, Requests by Role), and zero API key leakage verification.
- **Reports & CSV Data Export Tests (19 tests in `reports`)**: Administrative reporting aggregations, multi-dimensional filters, dynamic CSV data exports for projects, cities, departments, users, and budgets, Planner portfolio reports dashboard, breakdown tables by status and sector, Planner CSV exports (`my_projects`, `infrastructure`, `sustainability`, `milestones`) with strict privacy boundaries, Analyst reporting hub with category and domain breakdowns, Analyst dynamic CSV exports (`datasets`, `validation`, `analytics`, `insights`), Public Viewer reports catalog with PDF/document downloads, 404 security on private reports, and export logging.
- **Audit Logs & In-App Notifications Tests (4 tests in `core`)**: System audit trail creation, search and filtering, notification dispatching, unread count tracking, and read state transitions.

---

## 7. Production Deployment & Security Checklist

- [x] **Secret Key**: Loaded strictly from `.env` via `python-dotenv`. Throws `ImproperlyConfigured` if missing.
- [x] **Debug Setting**: Toggled via `DEBUG=False` in `.env`.
- [x] **Allowed Hosts**: Explicitly configured via `ALLOWED_HOSTS` in `.env`.
- [x] **Database Isolation**: Least-privilege MySQL user `urbanverse_user` with grants scoped strictly to `urbanverse_db`.
- [x] **Session & Cookie Security**: `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SAMESITE="Lax"`, `SESSION_COOKIE_SECURE=True` (when `DEBUG=False`).
- [x] **CSRF Protection**: All form POST actions guarded by `{% csrf_token %}` and `CsrfViewMiddleware`.
- [x] **XSS Defenses**: Django template auto-escaping enabled; user inputs sanitized in `AIPromptBuilder` and `AIResponseParser`.
- [x] **SQL Injection Defense**: Django ORM parameterized queries exclusively; no raw string interpolation in queries.
- [x] **File Upload Security**: File extension and MIME validation, isolated `media/` directory storage, non-destructive cleaning generating separate version files.
- [x] **Role-Based Access Control**: Server-side view decorators (`@admin_required`, `@planner_required`, `@analyst_required`, `@viewer_required`) on every view.
- [x] **Static & Media Configuration**: Configured with `STATIC_ROOT` and `MEDIA_ROOT`.
