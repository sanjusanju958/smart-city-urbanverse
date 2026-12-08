"""
UrbanVerse - Analyst Workspace Mock & Demo Data Seeder
Populates comprehensive municipal civic datasets, schema profiling,
automated quality validation reports, urban analytics computations, and AI data insights.
"""

import io
import csv
import random
from datetime import datetime, timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import City
from datahub.models import Dataset, DatasetVersion, DataValidationReport
from datahub.services import process_dataset_ingestion, run_data_validation
from analytics.models import AnalyticsModelRun, DataInsight
from analytics.services import UrbanAnalyticsEngine, AIDataInsightsEngine

User = get_user_model()


def generate_bengaluru_traffic_csv() -> str:
    """Generates realistic transportation and traffic sensor records for Bengaluru."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "record_id", "corridor_name", "timestamp", "vehicle_count",
        "avg_speed_kmh", "congestion_index", "passenger_ridership", "peak_period"
    ])

    corridors = [
        "Outer Ring Road (Silk Board to Marathahalli)",
        "Hosur Road Expressway",
        "Old Airport Road",
        "Whitefield ITPL Corridor",
        "Kanakapura Road Metro Line",
        "Bellary Road Airport Expressway",
        "Electronic City Phase 1 Elevated Tollway"
    ]

    base_time = timezone.now() - timedelta(days=7)
    record_id = 1001

    for day in range(7):
        for hour in [8, 9, 10, 13, 14, 17, 18, 19, 21]:
            t = base_time + timedelta(days=day, hours=hour, minutes=random.randint(0, 50))
            is_peak = "YES" if hour in [8, 9, 10, 17, 18, 19] else "NO"

            for corridor in corridors:
                if is_peak == "YES":
                    vol = random.randint(2800, 4800)
                    speed = round(random.uniform(14.5, 28.0), 1)
                    congestion = round(random.uniform(68.0, 95.0), 1)
                    ridership = random.randint(18000, 34000)
                else:
                    vol = random.randint(900, 2200)
                    speed = round(random.uniform(32.0, 55.0), 1)
                    congestion = round(random.uniform(22.0, 48.0), 1)
                    ridership = random.randint(6000, 14000)

                writer.writerow([
                    record_id,
                    corridor,
                    t.strftime("%Y-%m-%d %H:%M:%S"),
                    vol,
                    speed,
                    congestion,
                    ridership,
                    is_peak
                ])
                record_id += 1

    return output.getvalue()


def generate_delhi_aqi_csv() -> str:
    """Generates ambient air quality monitoring telemetry for Delhi NCR."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "station_id", "station_name", "timestamp", "pm25",
        "pm10", "no2", "so2", "co", "aqi", "air_quality_category"
    ])

    stations = [
        ("DPCC_01", "Anand Vihar Civic Monitoring Station"),
        ("DPCC_02", "R.K. Puram Urban Background Sensor"),
        ("DPCC_03", "Punjabi Bagh Industrial Air Observatory"),
        ("DPCC_04", "Lodhi Road Institutional Green Belt"),
        ("DPCC_05", "Dwarka Sector 8 Sub-City Monitor"),
        ("DPCC_06", "Jahangirpuri North Gateway Station")
    ]

    base_time = timezone.now() - timedelta(days=6)

    for day in range(6):
        for hour in [6, 12, 18, 22]:
            t = base_time + timedelta(days=day, hours=hour)
            for sid, sname in stations:
                if "Anand Vihar" in sname or "Jahangirpuri" in sname:
                    pm25 = round(random.uniform(140.0, 285.0), 1)
                    pm10 = round(random.uniform(220.0, 420.0), 1)
                    no2 = round(random.uniform(45.0, 88.0), 1)
                    so2 = round(random.uniform(12.0, 28.0), 1)
                    co = round(random.uniform(1.8, 3.8), 2)
                    aqi = random.randint(280, 395)
                    cat = "Very Poor" if aqi < 350 else "Severe"
                elif "Lodhi" in sname:
                    pm25 = round(random.uniform(48.0, 95.0), 1)
                    pm10 = round(random.uniform(85.0, 160.0), 1)
                    no2 = round(random.uniform(22.0, 44.0), 1)
                    so2 = round(random.uniform(8.0, 16.0), 1)
                    co = round(random.uniform(0.6, 1.4), 2)
                    aqi = random.randint(110, 190)
                    cat = "Moderate" if aqi < 150 else "Poor"
                else:
                    pm25 = round(random.uniform(85.0, 175.0), 1)
                    pm10 = round(random.uniform(140.0, 260.0), 1)
                    no2 = round(random.uniform(32.0, 62.0), 1)
                    so2 = round(random.uniform(10.0, 22.0), 1)
                    co = round(random.uniform(1.1, 2.2), 2)
                    aqi = random.randint(190, 275)
                    cat = "Poor"

                writer.writerow([
                    sid,
                    sname,
                    t.strftime("%Y-%m-%d %H:%M:%S"),
                    pm25,
                    pm10,
                    no2,
                    so2,
                    co,
                    aqi,
                    cat
                ])

    return output.getvalue()


def generate_mumbai_solar_csv() -> str:
    """Generates smart grid rooftop solar generation metrics for Mumbai."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "feeder_id", "substation_name", "record_date", "installed_capacity_kw",
        "daily_generation_kwh", "peak_output_kw", "grid_stability_pct"
    ])

    substations = [
        ("FDR_BKC_01", "Bandra Kurla Complex Financial Feeder", 1250),
        ("FDR_AND_04", "Andheri East Industrial Solar Substation", 2400),
        ("FDR_NAR_02", "Nariman Point Commercial Feeder", 850),
        ("FDR_POW_03", "Powai Knowledge Corridor Feeder", 1600),
        ("FDR_WOR_01", "Worli Coastal Green Energy Grid", 980),
        ("FDR_THN_05", "Thane Municipal Rooftop Array", 1450)
    ]

    base_date = (timezone.now() - timedelta(days=25)).date()

    for d in range(25):
        curr_date = base_date + timedelta(days=d)
        for fid, sname, capacity in substations:
            # Efficiency factor based on solar irradiance (sunny coastal climate)
            efficiency = random.uniform(3.8, 5.2)  # kWh generated per kW installed
            daily_gen = round(capacity * efficiency, 1)
            peak_out = round(capacity * random.uniform(0.78, 0.94), 1)
            stability = round(random.uniform(96.2, 99.8), 2)

            writer.writerow([
                fid,
                sname,
                curr_date.strftime("%Y-%m-%d"),
                capacity,
                daily_gen,
                peak_out,
                stability
            ])

    return output.getvalue()


def generate_hyderabad_water_csv() -> str:
    """Generates municipal potable water pipeline sensor telemetry for Hyderabad."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "sensor_id", "reservoir_name", "timestamp", "pressure_bar",
        "flow_rate_lps", "ph_level", "turbidity_ntu", "chlorine_ppm"
    ])

    reservoirs = [
        ("HMW_ASIF_01", "Asif Nagar Master Reservoir Zone 2"),
        ("HMW_JUB_03", "Jubilee Hills Balancing Reservoir"),
        ("HMW_GACH_02", "Gachibowli Tech District Reservoir"),
        ("HMW_SEC_05", "Secunderabad Cantonment Distribution Tank"),
        ("HMW_KUK_04", "Kukatpally Housing Board Main Line")
    ]

    base_time = timezone.now() - timedelta(days=8)

    for day in range(8):
        for hour in [6, 9, 13, 17, 21]:
            t = base_time + timedelta(days=day, hours=hour)
            for sid, rname in reservoirs:
                pressure = round(random.uniform(2.8, 4.6), 2)
                flow = round(random.uniform(180.0, 420.0), 1)
                ph = round(random.uniform(7.15, 7.85), 2)
                turbidity = round(random.uniform(0.8, 2.4), 2)
                chlorine = round(random.uniform(0.45, 0.95), 2)

                writer.writerow([
                    sid,
                    rname,
                    t.strftime("%Y-%m-%d %H:%M:%S"),
                    pressure,
                    flow,
                    ph,
                    turbidity,
                    chlorine
                ])

    return output.getvalue()


def generate_pune_demographics_csv() -> str:
    """Generates ward-level demographics and civic amenities for Pune."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ward_no", "ward_name", "population", "households",
        "area_sqkm", "density_per_sqkm", "primary_schools",
        "healthcare_centers", "green_space_acres"
    ])

    wards = [
        (1, "Shivajinagar Municipal Ward", 84500, 19200, 6.2, 28, 6, 42.5),
        (2, "Kothrud South & Karve Road", 112000, 26500, 8.4, 34, 8, 55.0),
        (3, "Hadapsar Industrial & Residential", 145000, 32400, 12.1, 42, 9, 38.2),
        (4, "Viman Nagar & Nagar Road", 92000, 21800, 7.8, 30, 5, 48.0),
        (5, "Baner-Balewadi High Street", 78000, 18500, 9.5, 24, 4, 62.4),
        (6, "Aundh University Enclave", 68500, 16200, 5.8, 22, 5, 58.0),
        (7, "Kasba Peth Historic Core", 96000, 22100, 3.4, 36, 11, 14.2),
        (8, "Sinhagad Road Corridor", 128000, 29000, 10.2, 38, 7, 44.8)
    ]

    for no, name, pop, hh, area, schools, health, green in wards:
        density = round(pop / area, 1)
        writer.writerow([
            no, name, pop, hh, area, density, schools, health, green
        ])

    return output.getvalue()


def generate_ahmedabad_waste_csv() -> str:
    """Generates municipal solid waste collection fleet logistics for Ahmedabad."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "trip_id", "vehicle_number", "route_name", "waste_tonnage",
        "fuel_consumed_liters", "route_completion_pct", "collection_date"
    ])

    routes = [
        ("GJ-01-CZ-1102", "Ashram Road Commercial Sector Route"),
        ("GJ-01-CZ-1105", "S.G. Highway Retail & High-Rise Circuit"),
        ("GJ-01-CZ-1108", "Maninagar Residential East Route"),
        ("GJ-01-CZ-1114", "Satellite North & Vastrapur Lake Route"),
        ("GJ-01-CZ-1120", "Naroda Industrial Estate Bio-Waste Route"),
        ("GJ-01-CZ-1125", "Sabarmati Riverfront Civic Collection")
    ]

    base_date = (timezone.now() - timedelta(days=14)).date()
    trip_id = 5001

    for d in range(14):
        curr_date = base_date + timedelta(days=d)
        for vnum, rname in routes:
            tonnage = round(random.uniform(4.2, 9.8), 2)
            fuel = round(random.uniform(16.0, 32.5), 1)
            completion = round(random.uniform(92.0, 100.0), 1)

            writer.writerow([
                trip_id,
                vnum,
                rname,
                tonnage,
                fuel,
                completion,
                curr_date.strftime("%Y-%m-%d")
            ])
            trip_id += 1

    return output.getvalue()


def seed_analyst_mock_data(user=None, clear_existing=False) -> dict:
    """
    Core seeding routine for the Urban Analyst workspace.
    Creates rich CSV files, profiles schema, generates validation reports,
    executes multi-domain analytics, and synthesizes data insights.
    """
    if clear_existing:
        Dataset.objects.all().delete()
        AnalyticsModelRun.objects.all().delete()
        DataInsight.objects.all().delete()

    # 1. Resolve authorized analyst user
    if user is None or not user.is_authenticated:
        user = User.objects.filter(role=User.Role.ANALYST).first()
        if not user:
            user = User.objects.filter(is_superuser=True).first()
        if not user:
            user = User.objects.first()

    # 2. Resolve municipal cities
    cities = {c.name.lower(): c for c in City.objects.all()}
    city_blr = cities.get("bengaluru")
    city_del = cities.get("new delhi") or cities.get("delhi")
    city_mum = cities.get("mumbai")
    city_hyd = cities.get("hyderabad")
    city_pun = cities.get("pune")
    city_ahm = cities.get("ahmedabad")

    fallback_city = city_blr or City.objects.first()

    # 3. Dataset specifications to seed
    dataset_configs = [
        {
            "title": "Bengaluru Metro & Bus Corridor Transit Telemetry",
            "category": Dataset.Category.TRANSPORTATION,
            "city": city_blr or fallback_city,
            "data_source": "Bengaluru Smart Mobility Directorate (BMTC/BMRCL)",
            "description": "High-frequency passenger flow, vehicle velocity, and road corridor congestion telemetry across 7 key transit arterial routes.",
            "filename": "bengaluru_transit_corridor_telemetry.csv",
            "generator": generate_bengaluru_traffic_csv,
            "analytics_domain": AnalyticsModelRun.Domain.TRANSPORTATION,
            "status": Dataset.Status.VALIDATED,
        },
        {
            "title": "Delhi NCR Ambient Air Quality & Particulate Telemetry",
            "category": Dataset.Category.ENVIRONMENT,
            "city": city_del or fallback_city,
            "data_source": "Delhi Pollution Control Committee (DPCC)",
            "description": "Continuous ambient monitoring telemetry capturing PM2.5, PM10, Nitrogen Dioxide, and composite Air Quality Index values.",
            "filename": "delhi_ambient_aqi_monitoring.csv",
            "generator": generate_delhi_aqi_csv,
            "analytics_domain": AnalyticsModelRun.Domain.ENVIRONMENT,
            "status": Dataset.Status.VALIDATED,
        },
        {
            "title": "Mumbai Smart Grid Decentralized Rooftop Solar Generation",
            "category": Dataset.Category.ENERGY,
            "city": city_mum or fallback_city,
            "data_source": "Brihanmumbai Energy & Distribution Authority",
            "description": "Substation feeder telemetry tracking daily kilowatt-hour generation, peak solar output, and microgrid voltage stability.",
            "filename": "mumbai_rooftop_solar_generation.csv",
            "generator": generate_mumbai_solar_csv,
            "analytics_domain": AnalyticsModelRun.Domain.ENERGY,
            "status": Dataset.Status.VALIDATED,
        },
        {
            "title": "Hyderabad Municipal Potable Water Pipeline Sensors",
            "category": Dataset.Category.WATER,
            "city": city_hyd or fallback_city,
            "data_source": "HMWSSB Water Supply & Sewerage Board",
            "description": "Distribution network pressure, volumetric flow, turbidity, and chlorine residual sensors across 5 master balancing reservoirs.",
            "filename": "hyderabad_water_pressure_sensors.csv",
            "generator": generate_hyderabad_water_csv,
            "analytics_domain": AnalyticsModelRun.Domain.WATER,
            "status": Dataset.Status.VALIDATED,
        },
        {
            "title": "Pune Municipal Ward Demographics & Civic Amenities",
            "category": Dataset.Category.POPULATION,
            "city": city_pun or fallback_city,
            "data_source": "PMC Town Planning & Demographics Cell",
            "description": "Zonal population density, household counts, civic healthcare centers, primary schools, and green open space ratios.",
            "filename": "pune_ward_demographics_amenities.csv",
            "generator": generate_pune_demographics_csv,
            "analytics_domain": AnalyticsModelRun.Domain.POPULATION,
            "status": Dataset.Status.PROCESSED,
        },
        {
            "title": "Ahmedabad Automated Solid Waste Collection Fleet",
            "category": Dataset.Category.WASTE,
            "city": city_ahm or fallback_city,
            "data_source": "AMC Solid Waste Management Directorate",
            "description": "Daily route completion percentages, compactor waste tonnage, and fuel consumption logs across municipal wards.",
            "filename": "ahmedabad_waste_collection_fleet.csv",
            "generator": generate_ahmedabad_waste_csv,
            "analytics_domain": AnalyticsModelRun.Domain.WASTE,
            "status": Dataset.Status.PROCESSED,
        },
    ]

    seeded_datasets = []
    seeded_validations = []
    seeded_analytics = []
    seeded_insights = []

    for cfg in dataset_configs:
        # Check if already present to prevent duplicate accumulation
        existing = Dataset.objects.filter(title=cfg["title"]).first()
        if existing:
            dataset = existing
        else:
            csv_content = cfg["generator"]()
            csv_bytes = csv_content.encode("utf-8")

            dataset = Dataset(
                title=cfg["title"],
                description=cfg["description"],
                category=cfg["category"],
                city=cfg["city"],
                data_source=cfg["data_source"],
                original_filename=cfg["filename"],
                file_type=Dataset.FileType.CSV,
                file_size=len(csv_bytes),
                status=Dataset.Status.UPLOADED,
                uploaded_by=user,
                is_public=True,
            )
            dataset.file.save(cfg["filename"], ContentFile(csv_bytes), save=False)
            dataset.save()

            # Profile schema and record row count
            process_dataset_ingestion(dataset)

            # Generate quality validation report
            val_report = run_data_validation(dataset, user)
            seeded_validations.append(val_report)

            # Mark validated
            dataset.status = cfg["status"]
            dataset.save(update_fields=["status"])

        seeded_datasets.append(dataset)

        # Execute Analytics Model Run if domain is supported
        domain = cfg.get("analytics_domain")
        if domain:
            existing_run = AnalyticsModelRun.objects.filter(dataset=dataset, domain=domain).first()
            if not existing_run:
                try:
                    res = UrbanAnalyticsEngine.execute_domain_analysis(domain, dataset, city=dataset.city)
                    run_obj = AnalyticsModelRun.objects.create(
                        title=f"{dataset.title} — Statistical Analysis",
                        domain=domain,
                        dataset=dataset,
                        city=dataset.city,
                        parameters={"source": cfg["data_source"], "records_count": dataset.row_count},
                        results_summary=res.get("metrics", {}),
                        chart_data=res.get("chart_data", {}),
                        executed_by=user,
                        is_published=True,
                    )
                    seeded_analytics.append(run_obj)
                except Exception as e:
                    print(f"Analytics run warning for {dataset.title}: {e}")

        # Synthesize AI Data Insights
        existing_insights = DataInsight.objects.filter(dataset=dataset).count()
        if existing_insights == 0:
            try:
                insights = AIDataInsightsEngine.generate_insights_for_dataset(dataset, user)
                seeded_insights.extend(insights)
            except Exception as e:
                print(f"Insights synthesis warning for {dataset.title}: {e}")

    return {
        "datasets_count": len(seeded_datasets),
        "validations_count": len(seeded_validations),
        "analytics_count": len(seeded_analytics),
        "insights_count": len(seeded_insights),
    }
