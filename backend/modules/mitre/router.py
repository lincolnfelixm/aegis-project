"""API routes for MITRE ATT&CK Mapper module."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import List

from ai.router import get_ai_router, AIRouter
from ai.prompts.mitre import MITRE_MAPPING_PROMPT

router = APIRouter(prefix="/mitre", tags=["MITRE ATT&CK"])


class MITREMapRequest(BaseModel):
    description: str = Field(..., description="Natural language description or structured log/alert")


class TechniqueMatch(BaseModel):
    technique_id: str
    technique_name: str
    tactic: str
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = ""


class MITREMapResponse(BaseModel):
    techniques: List[TechniqueMatch] = []
    raw_input: str
    ai_provider: str = ""


@router.post("/map", response_model=MITREMapResponse)
async def map_to_mitre(
    data: MITREMapRequest,
    ai_router: AIRouter = Depends(get_ai_router),
) -> MITREMapResponse:
    """Map observed behavior to MITRE ATT&CK techniques using AI."""
    import json
    import re

    provider, provider_name, model_name = await ai_router.route("mitre_map")

    try:
        result_text = await provider.complete(
            system_prompt=MITRE_MAPPING_PROMPT,
            user_message=data.description,
            temperature=0.2,
            max_tokens=2048,
        )

        # Extract JSON from response
        match = re.search(r"\[.*\]", result_text, re.DOTALL)
        if match:
            raw_techniques = json.loads(match.group(0))
        else:
            raw_techniques = json.loads(result_text)

        techniques = [
            TechniqueMatch(
                technique_id=t.get("technique_id", ""),
                technique_name=t.get("technique_name", ""),
                tactic=t.get("tactic", ""),
                confidence=float(t.get("confidence", 0.5)),
                reasoning=t.get("reasoning", ""),
            )
            for t in raw_techniques
            if t.get("technique_id")
        ]
    except Exception:
        techniques = []

    return MITREMapResponse(
        techniques=techniques,
        raw_input=data.description,
        ai_provider=f"{provider_name} ({model_name})",
    )


@router.get("/tactics")
async def list_tactics() -> dict:
    """List MITRE ATT&CK Enterprise tactics."""
    return {
        "tactics": [
            {"id": "TA0001", "name": "Initial Access"},
            {"id": "TA0002", "name": "Execution"},
            {"id": "TA0003", "name": "Persistence"},
            {"id": "TA0004", "name": "Privilege Escalation"},
            {"id": "TA0005", "name": "Defense Evasion"},
            {"id": "TA0006", "name": "Credential Access"},
            {"id": "TA0007", "name": "Discovery"},
            {"id": "TA0008", "name": "Lateral Movement"},
            {"id": "TA0009", "name": "Collection"},
            {"id": "TA0010", "name": "Exfiltration"},
            {"id": "TA0011", "name": "Command and Control"},
            {"id": "TA0040", "name": "Impact"},
            {"id": "TA0042", "name": "Resource Development"},
            {"id": "TA0043", "name": "Reconnaissance"},
        ]
    }
