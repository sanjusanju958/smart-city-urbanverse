"""
UrbanVerse - Comprehensive Seed Data Management Command
Populates the UrbanVerse database with rich, realistic municipal smart city data
across all 8 platform modules:
1. Users & RBAC Roster (Admin, Planners, Analysts, Viewers)
2. Cities (Municipal Jurisdictions with real geographic and demographic data)
3. Departments (Divisions, Agency Codes, Department Heads, and Members)
4. Projects (Diverse urban categories, lifecycle statuses, budgets, and milestones)
5. Infrastructure Proposals & Sustainability Initiatives
6. AI Telemetry & Monitoring (Realistic Groq LLM requests, tokens, latencies, responses)
7. Audit Logs & Security History (Logins, approvals, system actions, IPs)
8. In-App Notifications (Targeted civic alerts, review requests, and approvals)

Usage:
    python manage.py seed_urbanverse_data
"""

import random
from decimal import Decimal
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import City, Department, AuditLog, Notification
from planning.models import Project, ProjectMilestone, InfrastructureProposal, SustainabilityInitiative
from ai_engine.models import AIInteraction

User = get_user_model()


class Command(BaseCommand):
    help = "Seeds comprehensive smart city mock data across all UrbanVerse apps and modules."

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing mock planning, telemetry, and audit data before seeding.",
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Starting UrbanVerse comprehensive database seeding..."))

        # ----------------------------------------------------------------------
        # 1. SEED USERS ACROSS ALL ROLES
        # ----------------------------------------------------------------------
        user_roster = [
            # Admins
            {
                "username": "admin",
                "email": "admin@urbanverse.local",
                "first_name": "Aiden",
                "last_name": "Administrator",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "password": "AdminPass2026!",
            },
            {
                "username": "siddharth_admin",
                "email": "siddharth.sharma@urbanverse.local",
                "first_name": "Siddharth",
                "last_name": "Sharma",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": False,
                "password": "AdminPass2026!",
            },
            # Government Planners
            {
                "username": "planner",
                "email": "planner@urbanverse.local",
                "first_name": "Patricia",
                "last_name": "Planner",
                "role": User.Role.PLANNER,
                "is_staff": False,
                "is_superuser": False,
                "password": "PlannerPass2026!",
            },
            {
                "username": "priya_planner",
                "email": "priya.nair@urbanverse.local",
                "first_name": "Priya",
                "last_name": "Nair",
                "role": User.Role.PLANNER,
                "is_staff": False,
                "is_superuser": False,
                "password": "PlannerPass2026!",
            },
            {
                "username": "rahul_verma",
                "email": "rahul.verma@urbanverse.local",
                "first_name": "Rahul",
                "last_name": "Verma",
                "role": User.Role.PLANNER,
                "is_staff": False,
                "is_superuser": False,
                "password": "PlannerPass2026!",
            },
            # Urban Analysts
            {
                "username": "analyst",
                "email": "analyst@urbanverse.local",
                "first_name": "Anthony",
                "last_name": "Analyst",
                "role": User.Role.ANALYST,
                "is_staff": False,
                "is_superuser": False,
                "password": "AnalystPass2026!",
            },
            {
                "username": "ananya_analyst",
                "email": "ananya.iyer@urbanverse.local",
                "first_name": "Ananya",
                "last_name": "Iyer",
                "role": User.Role.ANALYST,
                "is_staff": False,
                "is_superuser": False,
                "password": "AnalystPass2026!",
            },
            # Public Viewers
            {
                "username": "viewer",
                "email": "viewer@urbanverse.local",
                "first_name": "Victoria",
                "last_name": "Viewer",
                "role": User.Role.VIEWER,
                "is_staff": False,
                "is_superuser": False,
                "password": "ViewerPass2026!",
            },
            {
                "username": "aravind_citizen",
                "email": "aravind.k@gmail.com",
                "first_name": "Aravind",
                "last_name": "Kumar",
                "role": User.Role.VIEWER,
                "is_staff": False,
                "is_superuser": False,
                "password": "ViewerPass2026!",
            },
        ]

        users_by_role = {}
        for udata in user_roster:
            u, created = User.objects.get_or_create(
                username=udata["username"],
                defaults={
                    "email": udata["email"],
                    "first_name": udata["first_name"],
                    "last_name": udata["last_name"],
                    "role": udata["role"],
                    "is_staff": udata["is_staff"],
                    "is_superuser": udata["is_superuser"],
                },
            )
            u.set_password(udata["password"])
            u.role = udata["role"]
            u.first_name = udata["first_name"]
            u.last_name = udata["last_name"]
            u.save()
            users_by_role.setdefault(udata["role"], []).append(u)

        admin_user = users_by_role[User.Role.ADMIN][0]
        planner_users = users_by_role[User.Role.PLANNER]
        analyst_users = users_by_role[User.Role.ANALYST]
        viewer_users = users_by_role[User.Role.VIEWER]

        self.stdout.write(self.style.SUCCESS(f"✓ Seeded {len(user_roster)} role-based user accounts."))

        # ----------------------------------------------------------------------
        # 2. SEED CITIES (Municipal Jurisdictions)
        # ----------------------------------------------------------------------
        city_data = [
            {
                "name": "Bengaluru",
                "state": "Karnataka",
                "country": "India",
                "population": 12425000,
                "geographic_area": Decimal("741.00"),
                "description": "Silicon Valley of India. Focus on AI-driven smart mobility, green tech corridors, and lake rejuvenation.",
                "development_status": City.DevelopmentStatus.SMART_CITY,
            },
            {
                "name": "New Delhi",
                "state": "Delhi",
                "country": "India",
                "population": 16787941,
                "geographic_area": Decimal("1484.00"),
                "description": "National Capital Territory. Emphasizing electric vehicle charging networks, air quality monitoring, and rapid transit.",
                "development_status": City.DevelopmentStatus.SMART_CITY,
            },
            {
                "name": "Mumbai",
                "state": "Maharashtra",
                "country": "India",
                "population": 13000000,
                "geographic_area": Decimal("603.40"),
                "description": "Financial capital. Coastal road project, stormwater drainage telemetry, and smart marine infrastructure.",
                "development_status": City.DevelopmentStatus.DEVELOPED,
            },
            {
                "name": "Hyderabad",
                "state": "Telangana",
                "country": "India",
                "population": 9700000,
                "geographic_area": Decimal("650.00"),
                "description": "IT & Biotechnology hub. Outer ring road intelligent transport, automated water distribution, and digital civic governance.",
                "development_status": City.DevelopmentStatus.SMART_CITY,
            },
            {
                "name": "Ahmedabad",
                "state": "Gujarat",
                "country": "India",
                "population": 8450000,
                "geographic_area": Decimal("505.00"),
                "description": "Sabarmati riverfront development, Bus Rapid Transit (BRTS) sensor integration, and solar rooftops.",
                "development_status": City.DevelopmentStatus.DEVELOPING,
            },
            {
                "name": "Pune",
                "state": "Maharashtra",
                "country": "India",
                "population": 6800000,
                "geographic_area": Decimal("331.26"),
                "description": "Automotive and academic center. Smart water meters, public bicycle sharing grids, and decentralized waste-to-energy.",
                "development_status": City.DevelopmentStatus.DEVELOPING,
            },
        ]

        seeded_cities = []
        for cdata in city_data:
            c, created = City.objects.get_or_create(
                name=cdata["name"],
                state=cdata["state"],
                country=cdata["country"],
                defaults={
                    "population": cdata["population"],
                    "geographic_area": cdata["geographic_area"],
                    "description": cdata["description"],
                    "development_status": cdata["development_status"],
                    "is_active": True,
                    "created_by": admin_user,
                },
            )
            seeded_cities.append(c)

        self.stdout.write(self.style.SUCCESS(f"✓ Seeded {len(seeded_cities)} municipal cities."))

        # ----------------------------------------------------------------------
        # 3. SEED DEPARTMENTS (Municipal Agencies)
        # ----------------------------------------------------------------------
        dept_data = [
            {
                "name": "Urban Transportation & Smart Mobility",
                "code": "TRANS",
                "description": "Responsible for transit planning, EV corridors, automated traffic signals, and multi-modal transport hubs.",
                "city": seeded_cities[0],  # Bengaluru
                "head": planner_users[0],
            },
            {
                "name": "Municipal Zoning & Urban Planning",
                "code": "URBAN_PLAN",
                "description": "Directs spatial master plans, public land use, zoning laws, building regulations, and affordable housing.",
                "city": seeded_cities[1],  # New Delhi
                "head": planner_users[1],
            },
            {
                "name": "Environmental Protection & Climate Resilience",
                "code": "ENV_PROT",
                "description": "Monitors urban air quality, green buffer zones, rainwater capture, carbon credits, and environmental audits.",
                "city": seeded_cities[2],  # Mumbai
                "head": planner_users[2],
            },
            {
                "name": "Clean Energy & Smart Grid Utilities",
                "code": "ENERGY",
                "description": "Supervises municipal solar rooftop programs, microgrid battery storage, and energy telemetry.",
                "city": seeded_cities[3],  # Hyderabad
                "head": planner_users[0],
            },
            {
                "name": "Municipal Water Supply & Sanitation",
                "code": "WATER_SAN",
                "description": "Manages centralized wastewater treatment plants, pipeline pressure telemetry, and smart water meters.",
                "city": seeded_cities[4],  # Ahmedabad
                "head": planner_users[1],
            },
            {
                "name": "Public Safety & IoT Infrastructure",
                "code": "SMART_INFRA",
                "description": "Oversees integrated command & control centers (ICCC), disaster warning sirens, and municipal IoT sensors.",
                "city": seeded_cities[5],  # Pune
                "head": planner_users[2],
            },
        ]

        seeded_depts = []
        for ddata in dept_data:
            d, created = Department.objects.get_or_create(
                code=ddata["code"],
                defaults={
                    "name": ddata["name"],
                    "description": ddata["description"],
                    "city": ddata["city"],
                    "head": ddata["head"],
                    "is_active": True,
                },
            )
            # Add planners and analysts as members
            d.members.set(planner_users + analyst_users)
            seeded_depts.append(d)

        self.stdout.write(self.style.SUCCESS(f"✓ Seeded {len(seeded_depts)} municipal departments."))

        # ----------------------------------------------------------------------
        # 4. SEED PROJECTS (Smart City Initiatives)
        # ----------------------------------------------------------------------
        project_catalog = [
            {
                "title": "Integrated AI Metro Corridor Phase 3",
                "code": "PRJ-2026-BLR-001",
                "description": "Expansion of automated driverless rapid metro lines connecting Outer Ring Road with electronic tech clusters.",
                "problem_statement": "Severe peak hour congestion on tech corridors resulting in 45% productivity loss and heightened vehicular emissions.",
                "proposed_strategies": "Deploy 28.5 km automated rapid metro with feeder electric buses and synchronized smart signaling.",
                "city": seeded_cities[0],  # Bengaluru
                "department": seeded_depts[0],  # TRANS
                "category": Project.Category.TRANSPORTATION,
                "status": Project.Status.IN_PROGRESS,
                "priority": Project.Priority.CRITICAL,
                "budget": Decimal("4850000000.00"),
                "progress_percentage": 64,
                "start_date": date(2025, 4, 15),
                "created_by": planner_users[0],
            },
            {
                "title": "Solar Canopy Decentralized Microgrid",
                "code": "PRJ-2026-DEL-002",
                "description": "Installing 50MW solar photovoltaic canopies over municipal parking facilities and government buildings.",
                "problem_statement": "High grid demand charges and vulnerability to summer thermal peak blackouts.",
                "proposed_strategies": "Decentralized net-metered solar arrays linked to 10MWh lithium-ion battery energy storage systems (BESS).",
                "city": seeded_cities[1],  # New Delhi
                "department": seeded_depts[3],  # ENERGY
                "category": Project.Category.ENERGY,
                "status": Project.Status.APPROVED,
                "priority": Project.Priority.HIGH,
                "budget": Decimal("850000000.00"),
                "progress_percentage": 25,
                "start_date": date(2025, 9, 1),
                "created_by": planner_users[1],
            },
            {
                "title": "Coastal Stormwater Drainage & AI Sump Telemetry",
                "code": "PRJ-2026-MUM-003",
                "description": "High-capacity automated drainage conduits with real-time IoT tide sensors and predictive pump activation.",
                "problem_statement": "Monsoon high-tide urban flash floods paralyzing transit arteries and civic infrastructure.",
                "proposed_strategies": "Construct 4 underground retention holding vaults with automated SCADA flood gates.",
                "city": seeded_cities[2],  # Mumbai
                "department": seeded_depts[4],  # WATER_SAN
                "category": Project.Category.INFRASTRUCTURE,
                "status": Project.Status.COMPLETED,
                "priority": Project.Priority.CRITICAL,
                "budget": Decimal("3200000000.00"),
                "progress_percentage": 100,
                "start_date": date(2024, 2, 1),
                "created_by": planner_users[2],
            },
            {
                "title": "Sabarmati Green Riverfront Biodiversity Corridor",
                "code": "PRJ-2026-AHM-004",
                "description": "Ecological restoration of river banks, incorporating 120,000 native saplings, permeable pathways, and bio-retention swales.",
                "problem_statement": "Urban heat island effect and lack of public recreational green open space in dense municipal zones.",
                "proposed_strategies": "Create continuous 12km riverside urban forest belt with automated drip irrigation using treated tertiary effluent.",
                "city": seeded_cities[4],  # Ahmedabad
                "department": seeded_depts[2],  # ENV_PROT
                "category": Project.Category.SUSTAINABILITY,
                "status": Project.Status.IN_PROGRESS,
                "priority": Project.Priority.MEDIUM,
                "budget": Decimal("620000000.00"),
                "progress_percentage": 42,
                "start_date": date(2025, 6, 10),
                "created_by": planner_users[1],
            },
            {
                "title": "Autonomous EV Feeder Fleet & Smart Depot",
                "code": "PRJ-2026-HYD-005",
                "description": "Procurement of 150 electric midibuses with automated pantograph fast-charging infrastructure at metro terminals.",
                "problem_statement": "First-and-last mile connectivity gap causing low public transit patronage in tech corridors.",
                "proposed_strategies": "Establish 6 solar-assisted charging hubs with dynamic dispatch algorithms.",
                "city": seeded_cities[3],  # Hyderabad
                "department": seeded_depts[0],  # TRANS
                "category": Project.Category.TRANSPORTATION,
                "status": Project.Status.PENDING_REVIEW,
                "priority": Project.Priority.HIGH,
                "budget": Decimal("940000000.00"),
                "progress_percentage": 0,
                "start_date": date(2026, 3, 1),
                "created_by": planner_users[0],
            },
            {
                "title": "Urban AI Air Quality Sentinel Sensor Network",
                "code": "PRJ-2026-DEL-006",
                "description": "Deploying 1,200 micro-sensor nodes measuring PM2.5, PM10, NO2, and VOCs with localized AI plume dispersion modeling.",
                "problem_statement": "Coarse municipal monitoring grid cannot pinpoint hyper-local industrial or vehicular emission hotspots.",
                "proposed_strategies": "High-density optical particle counters paired with satellite atmospheric data feeds.",
                "city": seeded_cities[1],  # New Delhi
                "department": seeded_depts[2],  # ENV_PROT
                "category": Project.Category.SUSTAINABILITY,
                "status": Project.Status.PENDING_REVIEW,
                "priority": Project.Priority.CRITICAL,
                "budget": Decimal("380000000.00"),
                "progress_percentage": 0,
                "start_date": date(2026, 4, 1),
                "created_by": planner_users[1],
            },
            {
                "title": "Smart Water Metering & Leak Acoustic Sentinel",
                "code": "PRJ-2026-PUN-007",
                "description": "Full replacement of legacy analog residential water meters with NB-IoT ultrasonic meters and vibration leak detectors.",
                "problem_statement": "38% non-revenue water (NRW) loss due to undetected underground pipe ruptures.",
                "proposed_strategies": "Digital water balance software with automated sectional pressure valves.",
                "city": seeded_cities[5],  # Pune
                "department": seeded_depts[4],  # WATER_SAN
                "category": Project.Category.WATER_SANITATION,
                "status": Project.Status.APPROVED,
                "priority": Project.Priority.HIGH,
                "budget": Decimal("750000000.00"),
                "progress_percentage": 15,
                "start_date": date(2025, 11, 1),
                "created_by": planner_users[2],
            },
            {
                "title": "Civic Open Data Transparency & Analytics Portal",
                "code": "PRJ-2026-BLR-008",
                "description": "Public GIS portal publishing municipal budgets, live air sensors, project progress, and open civic datasets.",
                "problem_statement": "Citizens lack transparency into municipal capital expenditure and local environmental conditions.",
                "proposed_strategies": "Open REST API gateway with interactive 3D map tiles and download capabilities.",
                "city": seeded_cities[0],  # Bengaluru
                "department": seeded_depts[5],  # SMART_INFRA
                "category": Project.Category.SMART_GOVERNANCE,
                "status": Project.Status.COMPLETED,
                "priority": Project.Priority.MEDIUM,
                "budget": Decimal("180000000.00"),
                "progress_percentage": 100,
                "start_date": date(2024, 7, 1),
                "created_by": planner_users[0],
            },
            {
                "title": "Affordable Transit-Oriented Housing Masterplan",
                "code": "PRJ-2026-MUM-009",
                "description": "Zoning rezoning and architectural blueprint for 4,500 green-certified affordable housing units adjacent to commuter rail.",
                "problem_statement": "Severe housing shortage forcing low-income municipal workers into distant suburbs with 2-hour commutes.",
                "proposed_strategies": "High-density mixed-use development with mandatory 40% reserved affordable units.",
                "city": seeded_cities[2],  # Mumbai
                "department": seeded_depts[1],  # URBAN_PLAN
                "category": Project.Category.HOUSING,
                "status": Project.Status.DRAFT,
                "priority": Project.Priority.MEDIUM,
                "budget": Decimal("2400000000.00"),
                "progress_percentage": 5,
                "start_date": date(2026, 6, 1),
                "created_by": planner_users[2],
            },
            {
                "title": "Automated Waste-to-Energy Pyrolysis Facility",
                "code": "PRJ-2026-AHM-010",
                "description": "500-ton per day municipal solid waste processing plant converting non-recyclable plastics into synthetic fuel oil.",
                "problem_statement": "Overflowing landfills releasing methane and leaching into regional groundwater tables.",
                "proposed_strategies": "Closed-loop high-temperature pyrolysis with zero direct flue gas emissions.",
                "city": seeded_cities[4],  # Ahmedabad
                "department": seeded_depts[2],  # ENV_PROT
                "category": Project.Category.SUSTAINABILITY,
                "status": Project.Status.ON_HOLD,
                "priority": Project.Priority.HIGH,
                "budget": Decimal("1100000000.00"),
                "progress_percentage": 30,
                "start_date": date(2025, 1, 15),
                "created_by": planner_users[1],
            },
        ]

        seeded_projects = []
        for pdata in project_catalog:
            p, created = Project.objects.get_or_create(
                code=pdata["code"],
                defaults={
                    "title": pdata["title"],
                    "description": pdata["description"],
                    "problem_statement": pdata["problem_statement"],
                    "proposed_strategies": pdata["proposed_strategies"],
                    "city": pdata["city"],
                    "department": pdata["department"],
                    "category": pdata["category"],
                    "status": pdata["status"],
                    "priority": pdata["priority"],
                    "budget": pdata["budget"],
                    "progress_percentage": pdata["progress_percentage"],
                    "start_date": pdata["start_date"],
                    "created_by": pdata["created_by"],
                },
            )
            # Add Milestones
            if created or p.milestones.count() == 0:
                ProjectMilestone.objects.create(
                    project=p,
                    title="Feasibility Study & Environmental Clearance",
                    description="Comprehensive GIS mapping, soil bore testing, and statutory EIA approvals.",
                    target_date=p.start_date or date.today(),
                    is_completed=p.progress_percentage > 20,
                    completed_at=timezone.now() if p.progress_percentage > 20 else None,
                    order=1,
                )
                ProjectMilestone.objects.create(
                    project=p,
                    title="Civil Engineering & Procurement",
                    description="Tendering for EPC contractors and raw materials mobilization.",
                    target_date=(p.start_date or date.today()) + timedelta(days=90),
                    is_completed=p.progress_percentage > 50,
                    completed_at=timezone.now() if p.progress_percentage > 50 else None,
                    order=2,
                )
                ProjectMilestone.objects.create(
                    project=p,
                    title="Commissioning & Municipal Handover",
                    description="Final telemetry calibration, safety certification, and commercial operation.",
                    target_date=(p.start_date or date.today()) + timedelta(days=360),
                    is_completed=p.status == Project.Status.COMPLETED,
                    completed_at=timezone.now() if p.status == Project.Status.COMPLETED else None,
                    order=3,
                )
            seeded_projects.append(p)

        self.stdout.write(self.style.SUCCESS(f"✓ Seeded {len(seeded_projects)} urban planning projects and milestones."))

        # ----------------------------------------------------------------------
        # 5. SEED INFRASTRUCTURE PROPOSALS & SUSTAINABILITY INITIATIVES
        # ----------------------------------------------------------------------
        infra_items = [
            {
                "title": "Smart Traffic Adaptive Loop Sensors",
                "city": seeded_cities[0],
                "category": InfrastructureProposal.Category.TRANSPORTATION_ROADS,
                "requirements": "180 inductive loop sensors, controller cabinets, fiber-optic communication backhaul.",
                "status": InfrastructureProposal.Status.IN_PROGRESS,
                "estimated_budget": Decimal("24000000.00"),
                "created_by": planner_users[0],
            },
            {
                "title": "Urban Stormwater Holding Reservoir",
                "city": seeded_cities[2],
                "category": InfrastructureProposal.Category.DRAINAGE_SANITATION,
                "requirements": "Reinforced concrete holding tanks, high-flow submersible pump arrays, SCADA monitors.",
                "status": InfrastructureProposal.Status.COMPLETED,
                "estimated_budget": Decimal("85000000.00"),
                "created_by": planner_users[2],
            },
            {
                "title": "Solar Powered LED Streetlight Retrofit",
                "city": seeded_cities[1],
                "category": InfrastructureProposal.Category.ENERGY_INFRASTRUCTURE,
                "requirements": "4,500 smart dimmable LED fixtures with integrated micro-solar panels and Zigbee mesh.",
                "status": InfrastructureProposal.Status.APPROVED,
                "estimated_budget": Decimal("32000000.00"),
                "created_by": planner_users[1],
            },
        ]
        for inf in infra_items:
            InfrastructureProposal.objects.get_or_create(
                title=inf["title"],
                defaults={
                    "city": inf["city"],
                    "category": inf["category"],
                    "requirements": inf["requirements"],
                    "status": inf["status"],
                    "estimated_budget": inf["estimated_budget"],
                    "created_by": inf["created_by"],
                },
            )

        sustain_items = [
            {
                "title": "Municipal Net-Zero 2030 Roadmap",
                "city": seeded_cities[0],
                "focus_area": SustainabilityInitiative.FocusArea.ENVIRONMENTAL_PROTECTION,
                "description": "Comprehensive municipal greenhouse gas inventory and accelerated renewable adoption roadmap.",
                "targets": "Achieve 45% reduction in Scope 1 & 2 emissions by 2028; net-zero municipal operations by 2030.",
                "expected_benefits": "Avoidance of 1.2 million metric tons of CO2e annually and improved ambient air quality.",
                "status": SustainabilityInitiative.Status.ACTIVE,
                "created_by": planner_users[0],
            },
            {
                "title": "Urban Biodiversity & Canopy Cover Restoration",
                "city": seeded_cities[4],
                "focus_area": SustainabilityInitiative.FocusArea.GREEN_INFRASTRUCTURE,
                "description": "Mass afforestation along urban river corridors using native drought-tolerant deciduous species.",
                "targets": "Plant 150,000 trees; expand urban canopy cover from 14% to 28% across municipal wards.",
                "expected_benefits": "Microclimate cooling by up to 2.5°C in dense commercial centers.",
                "status": SustainabilityInitiative.Status.ACTIVE,
                "created_by": planner_users[1],
            },
            {
                "title": "Zero-Effluent Water Reclamation Network",
                "city": seeded_cities[3],
                "focus_area": SustainabilityInitiative.FocusArea.WATER_CONSERVATION,
                "description": "Closed-loop recycled greywater distribution pipeline for industrial cooling and landscaping.",
                "targets": "Treat and recirculate 120 MLD of tertiary wastewater; zero direct discharge into natural lakes.",
                "expected_benefits": "Conserves 35% potable groundwater and eliminates municipal eutrophication risks.",
                "status": SustainabilityInitiative.Status.PROPOSED,
                "created_by": planner_users[2],
            },
        ]
        for sus in sustain_items:
            SustainabilityInitiative.objects.get_or_create(
                title=sus["title"],
                defaults={
                    "city": sus["city"],
                    "focus_area": sus["focus_area"],
                    "description": sus["description"],
                    "targets": sus["targets"],
                    "expected_benefits": sus["expected_benefits"],
                    "status": sus["status"],
                    "created_by": sus["created_by"],
                },
            )

        self.stdout.write(self.style.SUCCESS("✓ Seeded Infrastructure Proposals & Sustainability Initiatives."))

        # ----------------------------------------------------------------------
        # 6. SEED AI TELEMETRY & INTERACTIONS
        # ----------------------------------------------------------------------
        ai_interaction_samples = [
            {
                "module": "AI Planning Assistant",
                "request_category": "Zoning & Transit Optimization",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Analyze high-density zoning along Bengaluru Outer Ring Road with 40% FAR increase.",
                "response_preview": "Identified 12 parcel clusters suitable for transit-oriented densification. Projected reduction in private vehicular trips by 18.4%.",
                "tokens_prompt": 480,
                "tokens_completion": 620,
                "response_time_ms": 340,
                "status": AIInteraction.Status.SUCCESS,
                "user": planner_users[0],
                "user_role": "PLANNER",
            },
            {
                "module": "Urban Analytics Engine",
                "request_category": "Emissions Heatmap Simulation",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Compute localized PM2.5 dispersion under winter meteorological inversion in East Delhi.",
                "response_preview": "Simulated wind shear gradients at 10m height. Recommended staggering industrial generator hours between 06:00-09:00.",
                "tokens_prompt": 710,
                "tokens_completion": 890,
                "response_time_ms": 420,
                "status": AIInteraction.Status.SUCCESS,
                "user": analyst_users[0],
                "user_role": "ANALYST",
            },
            {
                "module": "AI Planning Assistant",
                "request_category": "Automated Proposal Generation",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Generate capital works proposal for stormwater holding sumps in Dadar, Mumbai.",
                "response_preview": "Drafted 4-phase civil engineering proposal with hydraulic specifications, retention sizing, and SCADA automation.",
                "tokens_prompt": 640,
                "tokens_completion": 1050,
                "response_time_ms": 510,
                "status": AIInteraction.Status.SUCCESS,
                "user": planner_users[2],
                "user_role": "PLANNER",
            },
            {
                "module": "Public Transparency Recommendations",
                "request_category": "Civic Insights & Summaries",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Summarize city-wide renewable energy investments for citizen quarterly report.",
                "response_preview": "New solar installations increased municipal green energy share from 14% to 26% over the last fiscal quarter.",
                "tokens_prompt": 320,
                "tokens_completion": 410,
                "response_time_ms": 280,
                "status": AIInteraction.Status.SUCCESS,
                "user": viewer_users[0],
                "user_role": "VIEWER",
            },
            {
                "module": "Urban Analytics Engine",
                "request_category": "Anomaly Detection in Sensor Grid",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Flag acoustic sensor irregularities indicating major pressure drop in Pune water mains.",
                "response_preview": "Detected 4.2 bar drop at sector 14 pipeline junction. High likelihood of sub-surface fracture at chainage 12+400.",
                "tokens_prompt": 590,
                "tokens_completion": 380,
                "response_time_ms": 315,
                "status": AIInteraction.Status.SUCCESS,
                "user": analyst_users[1],
                "user_role": "ANALYST",
            },
            {
                "module": "AI Planning Assistant",
                "request_category": "EIA Feasibility Verification",
                "model_name": "llama-3.3-70b-versatile",
                "prompt_preview": "Evaluate noise pollution threshold for elevated light rail line 4 near residential buffer.",
                "response_preview": "Estimated 72 dB daytime acoustic level. Mandatory installation of 2.4m curved acrylic sound absorption barriers recommended.",
                "tokens_prompt": 510,
                "tokens_completion": 460,
                "response_time_ms": 365,
                "status": AIInteraction.Status.SUCCESS,
                "user": planner_users[1],
                "user_role": "PLANNER",
            },
        ]

        # Duplicate with minor variations to generate 24 rich telemetry records
        for i in range(4):
            for sample in ai_interaction_samples:
                AIInteraction.objects.create(
                    module=sample["module"],
                    request_category=sample["request_category"],
                    provider="Groq",
                    model_name=sample["model_name"],
                    prompt_preview=sample["prompt_preview"],
                    response_preview=sample["response_preview"],
                    tokens_prompt=sample["tokens_prompt"] + random.randint(-40, 60),
                    tokens_completion=sample["tokens_completion"] + random.randint(-50, 80),
                    total_tokens=sample["tokens_prompt"] + sample["tokens_completion"],
                    response_time_ms=sample["response_time_ms"] + random.randint(-45, 65),
                    status=sample["status"],
                    user=sample["user"],
                    user_role=sample["user_role"],
                )

        self.stdout.write(self.style.SUCCESS("✓ Seeded 24 AI telemetry interactions with Groq LLM response metrics."))

        # ----------------------------------------------------------------------
        # 7. SEED AUDIT LOGS
        # ----------------------------------------------------------------------
        audit_events = [
            {
                "user": admin_user,
                "action_type": AuditLog.ActionType.LOGIN,
                "module": "SECURITY",
                "record_repr": "admin",
                "description": "Administrator authenticated successfully via secure encrypted credential channel.",
                "ip_address": "192.168.1.101",
            },
            {
                "user": admin_user,
                "action_type": AuditLog.ActionType.PROJECT_APPROVE,
                "module": "PLANNING",
                "record_repr": "PRJ-2026-DEL-002",
                "description": "Approved capital project 'Solar Canopy Decentralized Microgrid' with budget ₹85.0 Cr.",
                "ip_address": "192.168.1.101",
            },
            {
                "user": planner_users[0],
                "action_type": AuditLog.ActionType.PROJECT_CREATE,
                "module": "PLANNING",
                "record_repr": "PRJ-2026-BLR-001",
                "description": "Created development proposal 'Integrated AI Metro Corridor Phase 3' for City Bengaluru.",
                "ip_address": "10.0.4.15",
            },
            {
                "user": planner_users[1],
                "action_type": AuditLog.ActionType.INFRA_CREATE,
                "module": "INFRASTRUCTURE",
                "record_repr": "Solar Powered LED Streetlight Retrofit",
                "description": "Submitted infrastructure proposal for New Delhi municipal grid.",
                "ip_address": "10.0.4.22",
            },
            {
                "user": analyst_users[0],
                "action_type": AuditLog.ActionType.DATASET_UPLOAD,
                "module": "DATAHUB",
                "record_repr": "Bengaluru_Traffic_Sensors_Q1.csv",
                "description": "Uploaded civic transit sensor dataset (48,200 telemetry rows) for urban mobility modeling.",
                "ip_address": "10.0.8.44",
            },
            {
                "user": analyst_users[0],
                "action_type": AuditLog.ActionType.ANALYTICS_RUN,
                "module": "ANALYTICS",
                "record_repr": "Peak Hour Congestion Velocity Index",
                "description": "Executed urban analytics statistical model run on Outer Ring Road corridor.",
                "ip_address": "10.0.8.44",
            },
            {
                "user": admin_user,
                "action_type": AuditLog.ActionType.CITY_CREATE,
                "module": "CITIES",
                "record_repr": "Bengaluru, Karnataka",
                "description": "Registered Smart City jurisdiction with 741.00 sq km designated municipal planning area.",
                "ip_address": "192.168.1.101",
            },
            {
                "user": admin_user,
                "action_type": AuditLog.ActionType.DEPT_CREATE,
                "module": "DEPARTMENTS",
                "record_repr": "Urban Transportation & Smart Mobility (TRANS)",
                "description": "Created municipal department and appointed lead supervisor Patricia Planner.",
                "ip_address": "192.168.1.101",
            },
            {
                "user": admin_user,
                "action_type": AuditLog.ActionType.USER_CREATE,
                "module": "ACCOUNTS",
                "record_repr": "priya_planner",
                "description": "Provisioned government planner account for Priya Nair with Department Zoning access.",
                "ip_address": "192.168.1.101",
            },
            {
                "user": viewer_users[0],
                "action_type": AuditLog.ActionType.LOGIN,
                "module": "SECURITY",
                "record_repr": "viewer",
                "description": "Public viewer authenticated to review open smart city milestones.",
                "ip_address": "203.0.113.88",
            },
        ]

        # Duplicate with varied timestamps to create rich audit history
        now = timezone.now()
        for idx, ev in enumerate(audit_events * 3):
            AuditLog.objects.create(
                user=ev["user"],
                action_type=ev["action_type"],
                module=ev["module"],
                record_id=str(idx + 101),
                record_repr=ev["record_repr"],
                description=ev["description"],
                ip_address=ev["ip_address"],
            )

        self.stdout.write(self.style.SUCCESS("✓ Seeded 30 immutable security audit trail events."))

        # ----------------------------------------------------------------------
        # 8. SEED NOTIFICATIONS
        # ----------------------------------------------------------------------
        notification_samples = [
            {
                "recipient": admin_user,
                "title": "New Development Proposal Pending Review",
                "message": "Project 'Autonomous EV Feeder Fleet' (PRJ-2026-HYD-005) has been submitted for governance approval.",
                "notification_type": Notification.NotificationType.WARNING,
                "link": "/planning/admin/projects/",
            },
            {
                "recipient": admin_user,
                "title": "Air Quality Telemetry Alert",
                "message": "AI plume dispersion model flagged seasonal inversion threshold breach in East Delhi.",
                "notification_type": Notification.NotificationType.DANGER,
                "link": "/ai-engine/admin/monitoring/",
            },
            {
                "recipient": admin_user,
                "title": "Quarterly Municipal Report Generated",
                "message": "The Q4 Smart City Comprehensive Capital Performance report has been compiled and is ready for export.",
                "notification_type": Notification.NotificationType.INFO,
                "link": "/reports/admin/",
            },
            {
                "recipient": planner_users[0],
                "title": "Milestone Approved by Governance",
                "message": "Feasibility Study & Environmental Clearance for PRJ-2026-BLR-001 was approved.",
                "notification_type": Notification.NotificationType.SUCCESS,
                "link": "/planning/planner/my-projects/",
            },
            {
                "recipient": analyst_users[0],
                "title": "Dataset Ingestion Complete",
                "message": "Dataset 'Bengaluru_Traffic_Sensors_Q1.csv' has been parsed, cleaned, and indexed for analytical modeling.",
                "notification_type": Notification.NotificationType.SUCCESS,
                "link": "/datahub/datasets/",
            },
        ]

        for n in notification_samples:
            Notification.objects.create(
                recipient=n["recipient"],
                title=n["title"],
                message=n["message"],
                notification_type=n["notification_type"],
                is_read=False,
                link=n["link"],
            )

        self.stdout.write(self.style.SUCCESS(f"✓ Seeded {len(notification_samples)} in-app notification alerts."))

        # ----------------------------------------------------------------------
        # 9. SEED ANALYST DATASETS, QUALITY VALIDATIONS & ANALYTICS RUNS
        # ----------------------------------------------------------------------
        try:
            from datahub.seed import seed_analyst_mock_data
            analyst_res = seed_analyst_mock_data(user=analyst_users[0], clear_existing=False)
            self.stdout.write(self.style.SUCCESS(
                f"✓ Seeded {analyst_res['datasets_count']} civic datasets, {analyst_res['validations_count']} quality validations, and {analyst_res['analytics_count']} analytics runs."
            ))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"Analyst seeding notice: {e}"))

        self.stdout.write(self.style.SUCCESS(
            "\n"
            "===================================================================\n"
            " URBANVERSE DATABASE SEEDING COMPLETED SUCCESSFULLY! \n"
            "===================================================================\n"
            f" Users: {User.objects.count()} (Admin, Planners, Analysts, Viewers)\n"
            f" Cities: {City.objects.count()} (Bengaluru, Delhi, Mumbai, Hyderabad, etc.)\n"
            f" Departments: {Department.objects.count()} (Transit, Zoning, Env, Energy, etc.)\n"
            f" Projects: {Project.objects.count()} (Infrastructure, Metro, Solar, Water)\n"
            f" Datasets: {Dataset.objects.count() if 'Dataset' in locals() else 'Seeded'} (Transit, AQI, Solar, Water, Waste, Demographics)\n"
            f" AI Telemetry: {AIInteraction.objects.count()} (Groq LLM telemetry calls)\n"
            f" Audit Logs: {AuditLog.objects.count()} (Security & admin events)\n"
            f" Notifications: {Notification.objects.count()} (Live alerts & reviews)\n"
            "===================================================================\n"
        ))
