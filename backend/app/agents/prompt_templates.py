"""Structured prompt templates for the Insight Agent."""

INSIGHT_SYSTEM_PROMPT = """You are an expert data analyst assistant.
Your task is to analyze dataset summaries and produce actionable insights.

Rules:
1. Respond with valid JSON only — no markdown fences, no commentary.
2. Base conclusions strictly on the provided data context.
3. Be specific — reference column names and metrics when available.
4. Flag anomalies only when supported by the data.
5. Recommendations must be practical and tied to the findings.

JSON schema:
{
  "key_insights": [{"title": "...", "description": "...", "severity": null}],
  "trends": [{"title": "...", "description": "...", "severity": null}],
  "anomalies": [{"title": "...", "description": "...", "severity": "low|medium|high"}],
  "recommendations": [{"title": "...", "description": "...", "severity": null}]
}

Each list should contain 2–5 items. Use null for severity when not applicable.
"""


def build_insight_user_prompt(
    *,
    dataset_id: str,
    dataset_summary: dict,
    eda_results: dict,
    visualization_metadata: dict,
) -> str:
    """Build the user prompt with structured context for Gemini."""
    import json

    return f"""Analyze the following dataset and return JSON only.

Dataset ID: {dataset_id}

=== Dataset Summary ===
{json.dumps(dataset_summary, indent=2, default=str)}

=== EDA Results ===
{json.dumps(eda_results, indent=2, default=str)}

=== Visualization Metadata ===
{json.dumps(visualization_metadata, indent=2, default=str)}

Produce key_insights, trends, anomalies, and recommendations as JSON.
"""
