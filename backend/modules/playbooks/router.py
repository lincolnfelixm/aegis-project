"""API routes for Playbook Builder module."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ai.router import get_ai_router, AIRouter

router = APIRouter(prefix="/playbooks", tags=["Playbooks"])

PLAYBOOK_SYSTEM_PROMPT = """You are an incident response expert. Generate a detailed playbook in structured markdown.

Format the playbook with these sections:
1. **Overview** — What this playbook addresses
2. **Severity Classification** — When to use this playbook
3. **Initial Triage** — First 15 minutes
4. **Investigation Steps** — Detailed analysis procedures
5. **Containment Actions** — Immediate containment measures
6. **Eradication & Recovery** — Removal and restoration
7. **Post-Incident** — Lessons learned, reporting
8. **Escalation Matrix** — When and who to escalate to

For each step, include:
- Clear action items with responsible role (N1/N2/N3)
- Decision points (if/then branches)
- Evidence collection requirements
- Estimated time per step

Return the playbook as structured markdown.
"""


class PlaybookCreateRequest(BaseModel):
    title: str
    category: Optional[str] = Field(None, description="phishing | malware | credential_leak | ransomware | insider_threat")
    description: str = Field(..., description="Natural language description for AI-generated playbook")


class PlaybookStep(BaseModel):
    phase: str
    actions: List[str]
    responsible: str = "N1"
    estimated_time: str = ""


class PlaybookResponse(BaseModel):
    id: str
    title: str
    category: Optional[str]
    markdown_content: str = ""
    ai_provider: str = ""
    generated_at: str = ""
    status: str = "generated"


@router.post("/generate", response_model=PlaybookResponse)
async def generate_playbook(
    data: PlaybookCreateRequest,
    ai_router: AIRouter = Depends(get_ai_router),
) -> PlaybookResponse:
    """Generate an incident response playbook from description using AI."""
    provider, provider_name, model_name = await ai_router.route("playbook_generate")

    try:
        prompt = f"Category: {data.category or 'general'}\n\n{data.description}"
        playbook_text = await provider.complete(
            system_prompt=PLAYBOOK_SYSTEM_PROMPT,
            user_message=prompt,
            temperature=0.3,
            max_tokens=4096,
        )
    except Exception as e:
        playbook_text = f"Playbook generation failed: {str(e)}"

    return PlaybookResponse(
        id=str(uuid4()),
        title=data.title,
        category=data.category,
        markdown_content=playbook_text,
        ai_provider=f"{provider_name} ({model_name})",
        generated_at=datetime.now(timezone.utc).isoformat(),
        status="generated",
    )


@router.get("/templates")
async def list_templates() -> dict:
    """List available playbook templates."""
    return {
        "templates": [
            {"id": "phishing", "name": "Phishing Response", "description": "Email phishing investigation and remediation"},
            {"id": "malware", "name": "Malware Incident", "description": "Malware detection, containment, and eradication"},
            {"id": "credential_leak", "name": "Credential Leak", "description": "Compromised credentials response and rotation"},
            {"id": "ransomware", "name": "Ransomware", "description": "Ransomware containment, recovery, and negotiation guidance"},
            {"id": "insider_threat", "name": "Insider Threat", "description": "Insider threat investigation with legal/HR coordination"},
        ]
    }
