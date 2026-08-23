import json

from service.prompt import CONTRACT_ANALYSIS_PROMPT
from models import ClauseAnalysis, RiskFlag, AnalysisResult

from google import genai

client = genai.Client()


async def analyze_contract_ai(
    contract_id: str,
    text_content: str
):
    prompt = CONTRACT_ANALYSIS_PROMPT.format(
        contract_text=text_content[:15000]
    )

    response = client.models.generate_content(
        model="gemini-3.7-flash",
        contents=prompt
    )

    print("Gemini response:")
    print(response.text)

    raw_text = response.text.strip()

    if raw_text.startswith("```json"):
        raw_text = raw_text[7:]

    if raw_text.startswith("```"):
        raw_text = raw_text[3:]

    if raw_text.endswith("```"):
        raw_text = raw_text[:-3]

    raw_text = raw_text.strip()

    analysis_data = json.loads(raw_text)

    key_clauses = [
        ClauseAnalysis(**clause)
        for clause in analysis_data.get("key_clauses", [])
    ]

    risk_flags = [
        RiskFlag(**risk)
        for risk in analysis_data.get("risk_flags", [])
    ]

    result = AnalysisResult(
        contract_id=contract_id,
        summary=analysis_data.get("summary", ""),
        contract_type=analysis_data.get(
            "contract_type",
            "Unknown"
        ),
        key_clauses=key_clauses,
        risk_flags=risk_flags,
        overall_risk_level=analysis_data.get(
            "overall_risk_level",
            "low"
        ),
        recommendations=analysis_data.get(
            "recommendations",
            []
        )
    )

    return result