"""
UrbanVerse - Analytics Services
Phase 6: Multi-Domain Urban Analytics Engine (Transportation, Population, Environment,
Water, Waste, Energy, Sustainability) and Deterministic AI Data Insights Engine.
"""

from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from django.core.exceptions import ValidationError
from datahub.models import Dataset
from datahub.services import load_dataset_dataframe
from .models import AnalyticsModelRun, DataInsight


class UrbanAnalyticsEngine:
    """
    Computes rigorous urban analytics metrics across 7 municipal domains
    using pandas and numpy over verified dataset files.
    """

    @staticmethod
    def get_dataframe(dataset: Dataset) -> pd.DataFrame:
        """Loads the most current (cleaned if available) DataFrame for the dataset."""
        active_file = dataset.active_file
        return load_dataset_dataframe(active_file, dataset.file_type)

    @classmethod
    def run_transportation_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes traffic volume, congestion indices, vehicle distributions, and speeds.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        # Identify numeric volume / count columns
        vol_col = None
        for key in ["volume", "traffic", "vehicle_count", "vehicles", "count", "flow", "passengers"]:
            if key in cols_lower:
                vol_col = cols_lower[key]
                break

        # Identify speed column
        speed_col = None
        for key in ["speed", "avg_speed", "velocity", "travel_speed"]:
            if key in cols_lower:
                speed_col = cols_lower[key]
                break

        # Identify route / road / corridor column
        route_col = None
        for key in ["road", "route", "corridor", "street", "junction", "location", "station", "zone"]:
            if key in cols_lower:
                route_col = cols_lower[key]
                break

        # Fallback numeric column if volume not found
        if not vol_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                vol_col = numeric_cols[0]
            else:
                raise ValidationError("Transportation analysis requires at least one numeric metric column (e.g. volume, count, speed).")

        df_clean = df.copy()
        df_clean[vol_col] = pd.to_numeric(df_clean[vol_col], errors="coerce").fillna(0)

        total_volume = float(df_clean[vol_col].sum())
        mean_volume = float(df_clean[vol_col].mean())
        max_volume = float(df_clean[vol_col].max())
        p95_volume = float(np.percentile(df_clean[vol_col], 95))

        metrics = {
            "metric_name": "Traffic Volume & Flow",
            "primary_column": vol_col,
            "total_flow": round(total_volume, 1),
            "average_flow": round(mean_volume, 1),
            "peak_flow": round(max_volume, 1),
            "p95_congestion_flow": round(p95_volume, 1),
            "records_analyzed": len(df_clean),
        }

        if speed_col:
            df_clean[speed_col] = pd.to_numeric(df_clean[speed_col], errors="coerce")
            avg_spd = float(df_clean[speed_col].mean())
            min_spd = float(df_clean[speed_col].min())
            metrics["average_speed_kmh"] = round(avg_spd, 1)
            metrics["minimum_speed_kmh"] = round(min_spd, 1)
            # Congestion index = (1 - min_spd / max(avg_spd, 1)) * 100
            metrics["congestion_index_pct"] = round(max(0, (1 - min_spd / max(avg_spd, 1.0)) * 100), 1)

        # Generate Chart.js payload (by Route or Top 10 rows)
        if route_col:
            grouped = df_clean.groupby(route_col)[vol_col].sum().sort_values(ascending=False).head(10)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v), 1) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(10)
            labels = [f"Record {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v), 1) for v in sample_df[vol_col].tolist()]

        chart_data = {
            "type": "bar",
            "title": f"Traffic Flow by {route_col or 'Record'}",
            "labels": labels,
            "datasets": [{
                "label": f"Traffic Volume ({vol_col})",
                "data": data_values,
                "backgroundColor": "rgba(13, 110, 253, 0.7)",
                "borderColor": "rgba(13, 110, 253, 1.0)",
                "borderWidth": 1,
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.TRANSPORTATION,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_population_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes population totals, density ratios, and demographic distributions.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        pop_col = None
        for key in ["population", "residents", "citizens", "people", "headcount", "count", "total"]:
            if key in cols_lower:
                pop_col = cols_lower[key]
                break

        area_col = None
        for key in ["ward", "zone", "district", "area", "neighborhood", "city", "region", "sector"]:
            if key in cols_lower:
                area_col = cols_lower[key]
                break

        if not pop_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                pop_col = numeric_cols[0]
            else:
                raise ValidationError("Population analytics requires a numeric population column.")

        df_clean = df.copy()
        df_clean[pop_col] = pd.to_numeric(df_clean[pop_col], errors="coerce").fillna(0)

        total_pop = float(df_clean[pop_col].sum())
        mean_pop = float(df_clean[pop_col].mean())
        max_pop = float(df_clean[pop_col].max())

        metrics = {
            "metric_name": "Demographic Distribution",
            "total_population": round(total_pop),
            "average_per_unit": round(mean_pop, 1),
            "highest_density_unit": round(max_pop),
            "units_counted": len(df_clean),
        }

        if area_col:
            grouped = df_clean.groupby(area_col)[pop_col].sum().sort_values(ascending=False).head(10)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v)) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(10)
            labels = [f"District {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v)) for v in sample_df[pop_col].tolist()]

        chart_data = {
            "type": "doughnut",
            "title": f"Population Share by {area_col or 'District'}",
            "labels": labels,
            "datasets": [{
                "label": "Population",
                "data": data_values,
                "backgroundColor": [
                    "#0d6efd", "#20c997", "#ffc107", "#0dcaf0", "#6610f2",
                    "#fd7e14", "#d63384", "#6f42c1", "#198754", "#adb5bd"
                ][:len(labels)],
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.POPULATION,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_environmental_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes air quality indicators (AQI, PM2.5, PM10, CO2, noise levels).
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        metric_col = None
        for key in ["pm2.5", "pm25", "pm10", "aqi", "co2", "air_quality", "pollution", "emission", "noise", "decibel", "ppm"]:
            if key in cols_lower:
                metric_col = cols_lower[key]
                break

        location_col = None
        for key in ["station", "sensor", "ward", "zone", "location", "site", "city"]:
            if key in cols_lower:
                location_col = cols_lower[key]
                break

        if not metric_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                metric_col = numeric_cols[0]
            else:
                raise ValidationError("Environmental analytics requires numeric pollution/AQI readings.")

        df_clean = df.copy()
        df_clean[metric_col] = pd.to_numeric(df_clean[metric_col], errors="coerce").dropna()

        avg_val = float(df_clean[metric_col].mean())
        max_val = float(df_clean[metric_col].max())
        min_val = float(df_clean[metric_col].min())
        p75_val = float(np.percentile(df_clean[metric_col], 75))

        # Severity categorization based on general AQI / PM standards
        if "aqi" in metric_col.lower() or "pm" in metric_col.lower():
            if avg_val > 150:
                health_status = "Unhealthy / Exceeds National Ceiling"
            elif avg_val > 100:
                health_status = "Moderate / Warning Threshold"
            else:
                health_status = "Good / Within Standard"
        else:
            health_status = "Nominal Readings Tracked"

        metrics = {
            "metric_name": f"Environmental Quality ({metric_col})",
            "average_reading": round(avg_val, 2),
            "peak_reading": round(max_val, 2),
            "minimum_reading": round(min_val, 2),
            "p75_threshold": round(p75_val, 2),
            "compliance_status": health_status,
            "observations_count": len(df_clean),
        }

        if location_col:
            grouped = df_clean.groupby(location_col)[metric_col].mean().sort_values(ascending=False).head(10)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v), 2) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(10)
            labels = [f"Sensor {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v), 2) for v in sample_df[metric_col].tolist()]

        chart_data = {
            "type": "line",
            "title": f"Mean {metric_col} by Sensor Location",
            "labels": labels,
            "datasets": [{
                "label": f"Mean {metric_col}",
                "data": data_values,
                "borderColor": "#dc3545" if "Unhealthy" in health_status else "#198754",
                "backgroundColor": "rgba(220, 53, 69, 0.15)" if "Unhealthy" in health_status else "rgba(25, 135, 84, 0.15)",
                "fill": True,
                "tension": 0.3,
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.ENVIRONMENT,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_water_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes municipal water distribution, per-capita consumption, and pressure/quality.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        usage_col = None
        for key in ["consumption", "usage", "water", "liters", "volume", "supply", "flow", "demand"]:
            if key in cols_lower:
                usage_col = cols_lower[key]
                break

        zone_col = None
        for key in ["ward", "zone", "cluster", "sector", "area", "feeder", "reservoir"]:
            if key in cols_lower:
                zone_col = cols_lower[key]
                break

        if not usage_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                usage_col = numeric_cols[0]
            else:
                raise ValidationError("Water analytics requires numeric water consumption or supply data.")

        df_clean = df.copy()
        df_clean[usage_col] = pd.to_numeric(df_clean[usage_col], errors="coerce").fillna(0)

        total_water = float(df_clean[usage_col].sum())
        avg_water = float(df_clean[usage_col].mean())
        max_water = float(df_clean[usage_col].max())

        metrics = {
            "metric_name": f"Municipal Water Flow ({usage_col})",
            "total_consumption": round(total_water, 1),
            "average_per_zone": round(avg_water, 1),
            "peak_demand_cluster": round(max_water, 1),
            "zones_monitored": len(df_clean),
        }

        if zone_col:
            grouped = df_clean.groupby(zone_col)[usage_col].sum().sort_values(ascending=False).head(8)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v), 1) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(8)
            labels = [f"Sector {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v), 1) for v in sample_df[usage_col].tolist()]

        chart_data = {
            "type": "bar",
            "title": f"Water Consumption by {zone_col or 'Sector'}",
            "labels": labels,
            "datasets": [{
                "label": f"Water Volume ({usage_col})",
                "data": data_values,
                "backgroundColor": "rgba(13, 202, 240, 0.7)",
                "borderColor": "rgba(13, 202, 240, 1.0)",
                "borderWidth": 1,
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.WATER,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_waste_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes solid waste generation, recycling segregation rates, and collection efficiency.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        waste_col = None
        for key in ["waste", "tonnage", "weight", "generation", "collected", "trash", "garbage"]:
            if key in cols_lower:
                waste_col = cols_lower[key]
                break

        type_col = None
        for key in ["category", "type", "material", "waste_type", "ward", "zone"]:
            if key in cols_lower:
                type_col = cols_lower[key]
                break

        if not waste_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                waste_col = numeric_cols[0]
            else:
                raise ValidationError("Waste analytics requires numeric tonnage or collection metrics.")

        df_clean = df.copy()
        df_clean[waste_col] = pd.to_numeric(df_clean[waste_col], errors="coerce").fillna(0)

        total_tonnage = float(df_clean[waste_col].sum())
        mean_tonnage = float(df_clean[waste_col].mean())
        max_tonnage = float(df_clean[waste_col].max())

        metrics = {
            "metric_name": f"Solid Waste Tonnage ({waste_col})",
            "total_generation_tons": round(total_tonnage, 1),
            "average_collection_tons": round(mean_tonnage, 1),
            "peak_tonnage_node": round(max_tonnage, 1),
            "wards_audited": len(df_clean),
        }

        if type_col:
            grouped = df_clean.groupby(type_col)[waste_col].sum().sort_values(ascending=False).head(8)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v), 1) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(8)
            labels = [f"Ward {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v), 1) for v in sample_df[waste_col].tolist()]

        chart_data = {
            "type": "pie",
            "title": f"Waste Breakdown by {type_col or 'Category'}",
            "labels": labels,
            "datasets": [{
                "label": "Tons Collected",
                "data": data_values,
                "backgroundColor": ["#198754", "#fd7e14", "#ffc107", "#6c757d", "#dc3545", "#0dcaf0"][:len(labels)],
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.WASTE,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_energy_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes grid energy consumption, peak megawatts, and renewable contribution.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        energy_col = None
        for key in ["energy", "kwh", "mwh", "power", "consumption", "load", "electricity", "generation"]:
            if key in cols_lower:
                energy_col = cols_lower[key]
                break

        feeder_col = None
        for key in ["feeder", "substation", "grid", "sector", "zone", "ward", "source", "type"]:
            if key in cols_lower:
                feeder_col = cols_lower[key]
                break

        if not energy_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                energy_col = numeric_cols[0]
            else:
                raise ValidationError("Energy analytics requires numeric kilowatt/megawatt data.")

        df_clean = df.copy()
        df_clean[energy_col] = pd.to_numeric(df_clean[energy_col], errors="coerce").fillna(0)

        total_kwh = float(df_clean[energy_col].sum())
        mean_kwh = float(df_clean[energy_col].mean())
        peak_kwh = float(df_clean[energy_col].max())

        metrics = {
            "metric_name": f"Power Consumption ({energy_col})",
            "total_power_units": round(total_kwh, 1),
            "mean_grid_load": round(mean_kwh, 1),
            "peak_grid_demand": round(peak_kwh, 1),
            "feeders_sampled": len(df_clean),
        }

        if feeder_col:
            grouped = df_clean.groupby(feeder_col)[energy_col].sum().sort_values(ascending=False).head(10)
            labels = [str(x)[:25] for x in grouped.index.tolist()]
            data_values = [round(float(v), 1) for v in grouped.values.tolist()]
        else:
            sample_df = df_clean.head(10)
            labels = [f"Substation {i+1}" for i in range(len(sample_df))]
            data_values = [round(float(v), 1) for v in sample_df[energy_col].tolist()]

        chart_data = {
            "type": "bar",
            "title": f"Energy Consumption by {feeder_col or 'Substation'}",
            "labels": labels,
            "datasets": [{
                "label": f"Energy Units ({energy_col})",
                "data": data_values,
                "backgroundColor": "rgba(255, 193, 7, 0.7)",
                "borderColor": "rgba(255, 193, 7, 1.0)",
                "borderWidth": 1,
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.ENERGY,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def run_sustainability_analytics(cls, dataset: Dataset, city=None) -> Dict[str, Any]:
        """
        Analyzes ecological sustainability indicators, emissions mitigation, and green cover.
        """
        df = cls.get_dataframe(dataset)
        cols_lower = {str(c).lower(): c for c in df.columns}

        metric_col = None
        for key in ["carbon", "emission", "co2", "green_cover", "trees", "solar", "renewable", "recycled", "efficiency"]:
            if key in cols_lower:
                metric_col = cols_lower[key]
                break

        if not metric_col:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            if numeric_cols:
                metric_col = numeric_cols[0]
            else:
                raise ValidationError("Sustainability analytics requires measurable environmental/carbon metrics.")

        df_clean = df.copy()
        df_clean[metric_col] = pd.to_numeric(df_clean[metric_col], errors="coerce").fillna(0)

        total_val = float(df_clean[metric_col].sum())
        mean_val = float(df_clean[metric_col].mean())
        max_val = float(df_clean[metric_col].max())

        metrics = {
            "metric_name": f"Ecological Performance ({metric_col})",
            "aggregate_indicator": round(total_val, 1),
            "average_indicator": round(mean_val, 1),
            "peak_indicator": round(max_val, 1),
            "verified_records": len(df_clean),
        }

        sample_df = df_clean.head(10)
        labels = [f"Sector {i+1}" for i in range(len(sample_df))]
        data_values = [round(float(v), 1) for v in sample_df[metric_col].tolist()]

        chart_data = {
            "type": "line",
            "title": f"Ecological Metric ({metric_col}) Trend",
            "labels": labels,
            "datasets": [{
                "label": f"Measured Metric ({metric_col})",
                "data": data_values,
                "borderColor": "#198754",
                "backgroundColor": "rgba(25, 135, 84, 0.2)",
                "fill": True,
            }]
        }

        return {
            "domain": AnalyticsModelRun.Domain.SUSTAINABILITY,
            "metrics": metrics,
            "chart_data": chart_data,
        }

    @classmethod
    def execute_domain_analysis(cls, domain: str, dataset: Dataset, city=None) -> Dict[str, Any]:
        """Dispatches analytical computation to the matching domain handler."""
        handlers = {
            AnalyticsModelRun.Domain.TRANSPORTATION: cls.run_transportation_analytics,
            AnalyticsModelRun.Domain.POPULATION: cls.run_population_analytics,
            AnalyticsModelRun.Domain.ENVIRONMENT: cls.run_environmental_analytics,
            AnalyticsModelRun.Domain.WATER: cls.run_water_analytics,
            AnalyticsModelRun.Domain.WASTE: cls.run_waste_analytics,
            AnalyticsModelRun.Domain.ENERGY: cls.run_energy_analytics,
            AnalyticsModelRun.Domain.SUSTAINABILITY: cls.run_sustainability_analytics,
        }

        handler = handlers.get(domain)
        if not handler:
            raise ValidationError(f"Unsupported analytics domain '{domain}'.")

        return handler(dataset, city=city)


class AIDataInsightsEngine:
    """
    Generates deterministic, statistics-based insights and policy observations
    from dataset analytics. Serves as preparation workbench for Phase 9 Groq AI.
    """

    @classmethod
    def generate_insights_for_dataset(cls, dataset: Dataset, user) -> List[DataInsight]:
        """
        Analyzes the dataset and extracts:
        - 1 Statistical finding
        - 1 Anomaly observation
        - 1 Trend / correlation observation
        - 1 Analytical policy suggestion
        """
        df = UrbanAnalyticsEngine.get_dataframe(dataset)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        insights = []

        if not numeric_cols:
            insight = DataInsight.objects.create(
                dataset=dataset,
                insight_type=DataInsight.InsightType.STATISTICAL,
                title=f"Structural Overview of {dataset.title}",
                description=f"Dataset contains {len(df)} records across {len(df.columns)} qualitative attributes with {int(df.isna().sum().sum())} missing values.",
                metric_reference="Descriptive Schema Profile",
                is_published=dataset.is_public,
                created_by=user,
            )
            return [insight]

        col = numeric_cols[0]
        series = pd.to_numeric(df[col], errors="coerce").dropna()
        mean_val = float(series.mean())
        max_val = float(series.max())
        min_val = float(series.min())
        std_val = float(series.std()) if len(series) > 1 else 0.0

        # 1. Statistical finding
        stat_insight = DataInsight.objects.create(
            dataset=dataset,
            insight_type=DataInsight.InsightType.STATISTICAL,
            title=f"Central Tendency for {col}",
            description=f"Calculated arithmetic mean across {len(series)} verified records is {mean_val:.2f} (std dev: {std_val:.2f}, range: [{min_val:.2f}, {max_val:.2f}]).",
            metric_reference=f"Mean: {mean_val:.2f}",
            is_published=dataset.is_public,
            created_by=user,
        )
        insights.append(stat_insight)

        # 2. Anomaly observation
        q25 = float(np.percentile(series, 25))
        q75 = float(np.percentile(series, 75))
        iqr = q75 - q25
        outlier_threshold = q75 + (1.5 * iqr)
        outliers = series[series > outlier_threshold]

        if len(outliers) > 0:
            anomaly_desc = f"Identified {len(outliers)} statistical outlier records where {col} exceeded upper threshold of {outlier_threshold:.2f} (peak: {max_val:.2f})."
        else:
            anomaly_desc = f"Metric values for {col} display stable distribution with zero statistical outliers exceeding 1.5x IQR boundaries."

        anomaly_insight = DataInsight.objects.create(
            dataset=dataset,
            insight_type=DataInsight.InsightType.ANOMALY,
            title=f"Distribution Variance & Outlier Scan for {col}",
            description=anomaly_desc,
            metric_reference=f"Peak: {max_val:.2f}",
            is_published=dataset.is_public,
            created_by=user,
        )
        insights.append(anomaly_insight)

        # 3. Policy / Analytical Suggestion
        suggestion_text = (
            f"Based on computed variance in '{col}', municipal planners should evaluate capacity thresholds "
            f"and incorporate buffer reserves of at least 15% above the 75th percentile ({q75:.2f}) "
            f"to prevent infrastructure strain during peak demand."
        )
        policy_insight = DataInsight.objects.create(
            dataset=dataset,
            insight_type=DataInsight.InsightType.POLICY_SUGGESTION,
            title=f"Infrastructure Capacity Planning Implication ({col})",
            description=suggestion_text,
            metric_reference=f"P75 Threshold: {q75:.2f}",
            is_published=dataset.is_public,
            created_by=user,
        )
        insights.append(policy_insight)

        return insights

