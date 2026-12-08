"""
UrbanVerse - AI Prompt Builder Service
Phase 8: Role-Specific, Sanitized, Context-Aware Prompt Construction.
"""

import re
import html
from typing import Dict, Any, List, Optional


class AIPromptBuilder:
    """
    Constructs secure, sanitized, role-specific system and user prompts
    for Groq generative intelligence pipelines.
    """

    MAX_INPUT_LENGTH = 2000

    @classmethod
    def sanitize_input(cls, text: Optional[str], max_len: int = MAX_INPUT_LENGTH) -> str:
        """
        Sanitizes input strings:
        - Strips HTML tags and unescapes XML entities
        - Normalizes Unicode whitespace and removes control characters
        - Truncates to max_len to protect token limits
        """
        if not text:
            return ""

        # Remove HTML tags
        clean = re.sub(r"<[^>]+>", "", str(text))
        clean = html.unescape(clean)

        # Remove non-printable control characters (except newline, tab)
        clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", clean)

        # Normalize whitespace
        clean = clean.strip()
        if len(clean) > max_len:
            clean = clean[:max_len] + "..."

        return clean

    @classmethod
    def build_planner_proposal_prompt(
        cls,
        municipality: str,
        category: str,
        title: str,
        problem_statement: str,
        strategies: str = "",
        capability: str = "proposal_drafting",
    ) -> List[Dict[str, str]]:
        """
        Constructs a structured prompt for the Government Planner AI Planning Assistant.
        Enforces a strict 10-section JSON output schema.
        """
        clean_city = cls.sanitize_input(municipality, max_len=100) or "Metropolitan Municipality"
        clean_cat = cls.sanitize_input(category, max_len=80) or "Urban Development"
        clean_title = cls.sanitize_input(title, max_len=200) or "Smart City Development Initiative"
        clean_problem = cls.sanitize_input(problem_statement, max_len=1500)
        clean_strategies = cls.sanitize_input(strategies, max_len=1500)

        system_prompt = (
            "You are UrbanVerse's Generative AI Smart City Planning Assistant, an expert in municipal infrastructure, "
            "zoning laws, climate resilience, and transit planning. "
            "Your role is to formulate comprehensive, actionable, and rigorously structured draft proposals "
            "for municipal government planners. "
            "CRITICAL INSTRUCTION: You MUST respond strictly in valid JSON format. "
            "The JSON object MUST contain exactly these 10 top-level keys:\n"
            "1. 'executive_summary': Concise executive overview of the project proposal.\n"
            "2. 'existing_problem': Detailed analysis of the municipal deficits and congestion bottlenecks.\n"
            "3. 'proposed_solution': Multi-faceted civil, digital, and policy interventions.\n"
            "4. 'infrastructure_requirements': Physical, technological, and utility assets required.\n"
            "5. 'environmental_impact': Environmental and carbon footprint analysis.\n"
            "6. 'estimated_timeline': Phased schedule with milestones (e.g. Q1-Q4 milestones).\n"
            "7. 'expected_outcomes': Measurable civic KPIs, economic gains, and community benefits.\n"
            "8. 'risks_and_constraints': Financial, regulatory, topographical, and political risks.\n"
            "9. 'sustainability_considerations': Climate adaptation, circular economy, and energy efficiency.\n"
            "10. 'recommended_next_steps': Actionable immediate steps for the planning commission.\n\n"
            "DO NOT include markdown code fences or conversational text outside the JSON object."
        )

        user_content = (
            f"Generate a comprehensive draft proposal for the following municipal planning scenario:\n\n"
            f"- Target Municipality: {clean_city}\n"
            f"- Project Sector / Category: {clean_cat}\n"
            f"- Working Title: {clean_title}\n"
            f"- Planning Capability Mode: {capability}\n"
            f"- Problem Statement: {clean_problem}\n"
        )
        if clean_strategies:
            user_content += f"- Planner's Proposed Strategies: {clean_strategies}\n"

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

    @classmethod
    def build_analyst_insights_prompt(
        cls,
        dataset_title: str,
        category: str,
        city_name: str,
        row_count: int,
        column_count: int,
        columns_schema: Dict[str, Any],
        validation_summary: Optional[Dict[str, Any]] = None,
        analytics_metrics: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, str]]:
        """
        Constructs a prompt for the Urban Analyst AI Data Insights console.
        Uses ONLY aggregated mathematical summaries and metadata. Never row-level PII.
        """
        clean_title = cls.sanitize_input(dataset_title, max_len=150)
        clean_cat = cls.sanitize_input(category, max_len=80)
        clean_city = cls.sanitize_input(city_name, max_len=100) or "Universal Municipality"

        # Format column summaries safely
        col_summaries = []
        for col_name, meta in list(columns_schema.items())[:15]:
            if isinstance(meta, dict):
                dtype = meta.get("dtype", "unknown")
                missing = meta.get("missing", 0)
            else:
                dtype = str(meta)
                missing = 0
            col_summaries.append(f"• {col_name} ({dtype}, {missing} missing)")

        cols_text = "\n".join(col_summaries) if col_summaries else "Standard municipal schema"

        # Format validation metrics
        val_text = "Quality score: 100.0% (No anomalies detected)"
        if validation_summary:
            score = validation_summary.get("quality_score", 100.0)
            duplicates = validation_summary.get("duplicate_rows", 0)
            missing = validation_summary.get("missing_cells", 0)
            val_text = f"Quality score: {score}%, Duplicates: {duplicates}, Missing cells: {missing}"

        # Format computed analytical metrics
        metrics_text = "Standard domain calculations"
        if analytics_metrics:
            metrics_text = ", ".join([f"{k}: {v}" for k, v in list(analytics_metrics.items())[:8]])

        system_prompt = (
            "You are UrbanVerse's Senior AI Urban Analytics Engine. You synthesize empirical, data-driven "
            "insights from verified municipal datasets. "
            "DATA INTEGRITY & ETHICAL RULES:\n"
            "1. NEVER invent numbers or metrics not present in the summary context.\n"
            "2. Distinguish empirical observations from predictive hypotheses.\n"
            "3. State clearly that correlation does not prove causation.\n"
            "4. Respond strictly in valid JSON format containing a list of objects under key 'insights'.\n"
            "Each object must have:\n"
            "  - 'title': Concise headline of the finding.\n"
            "  - 'insight_type': Exactly one of ['STATISTICAL', 'ANOMALY', 'TREND', 'POLICY_SUGGESTION'].\n"
            "  - 'metric_reference': Quantitative metric reference (e.g. 'Average Traffic Flow 1420 veh/hr').\n"
            "  - 'description': Analytical narrative explaining the observation, potential root cause, and civic implication.\n"
            "Provide 4 to 6 insightful observations."
        )

        user_content = (
            f"Analyze the following aggregated municipal dataset summary:\n\n"
            f"Dataset Title: {clean_title}\n"
            f"Domain Category: {clean_cat}\n"
            f"Municipality: {clean_city}\n"
            f"Dimensions: {row_count} rows, {column_count} columns\n"
            f"Data Quality Audit: {val_text}\n"
            f"Columns Profile:\n{cols_text}\n"
            f"Computed Domain Metrics: {metrics_text}\n"
        )

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

    @classmethod
    def build_viewer_recommendations_prompt(
        cls,
        published_projects: List[Dict[str, Any]],
        sustainability_initiatives: List[Dict[str, Any]],
        published_indicators: List[Dict[str, Any]],
    ) -> List[Dict[str, str]]:
        """
        Constructs a prompt for public civic transparency summaries.
        Strictly consumes only approved and published data.
        """
        proj_lines = [
            f"• {p.get('title')} ({p.get('city')}, {p.get('category')}): {p.get('progress')}% completed, Budget ${p.get('budget')}"
            for p in published_projects[:5]
        ]
        sustain_lines = [
            f"• {s.get('title')} ({s.get('city')}): {s.get('focus_area')} — Targets: {s.get('targets')}"
            for s in sustainability_initiatives[:5]
        ]
        indic_lines = [
            f"• {ind.get('title')} ({ind.get('city')}, {ind.get('domain')}): {ind.get('summary')}"
            for ind in published_indicators[:5]
        ]

        system_prompt = (
            "You are UrbanVerse's Public Citizen Transparency AI. "
            "Your role is to explain approved municipal initiatives and climate milestones to citizens in clear, "
            "inspiring, and accessible language. "
            "Respond strictly in valid JSON format containing a list under key 'recommendations'. "
            "Each item must have:\n"
            "  - 'title': Plain-language civic title.\n"
            "  - 'insight_type': 'POLICY_SUGGESTION' or 'TREND'.\n"
            "  - 'metric_reference': Key benchmark or progress percentage.\n"
            "  - 'description': Citizen-oriented summary explaining why this initiative matters to daily life."
        )

        user_content = (
            "Summarize the following approved municipal projects and sustainability achievements for the public:\n\n"
            "Approved Public Projects:\n" + ("\n".join(proj_lines) if proj_lines else "Ongoing development") + "\n\n"
            "Active Sustainability Milestones:\n" + ("\n".join(sustain_lines) if sustain_lines else "Standard ecological compliance") + "\n\n"
            "Published Civic Indicators:\n" + ("\n".join(indic_lines) if indic_lines else "Empirical standards active")
        )

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

