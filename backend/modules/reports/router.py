"""API routes for Report Generator module."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ai.router import get_ai_router, AIRouter
from ai.prompts.report import INCIDENT_REPORT_PROMPT, EXECUTIVE_SUMMARY_PROMPT

router = APIRouter(prefix="/reports", tags=["Reports"])


class ReportRequest(BaseModel):
    template_type: str = Field(..., description="incident_report | purple_team | pentest | executive_summary")
    data: Dict[str, Any] = Field(..., description="Structured data to populate the report")
    title: str = Field(..., description="Report title")
    output_format: str = Field(default="markdown", description="markdown | pdf | docx (pdf/docx coming soon)")


class ReportSection(BaseModel):
    heading: str
    content: str


class ReportResponse(BaseModel):
    id: str
    title: str
    template_type: str
    sections: List[ReportSection] = []
    markdown_content: str = ""
    ai_provider: str = ""
    generated_at: str = ""
    status: str = "generated"


@router.post("/generate", response_model=ReportResponse)
async def generate_report(
    data: ReportRequest,
    ai_router: AIRouter = Depends(get_ai_router),
) -> ReportResponse:
    """Generate a professional incident report from structured data using AI."""
    import json

    prompt_map = {
        "incident_report": INCIDENT_REPORT_PROMPT,
        "executive_summary": EXECUTIVE_SUMMARY_PROMPT,
    }
    system_prompt = prompt_map.get(data.template_type, INCIDENT_REPORT_PROMPT)

    provider, provider_name, model_name = await ai_router.route("report_generate")

    try:
        report_text = await provider.complete(
            system_prompt=system_prompt,
            user_message=f"Report title: {data.title}\n\nData:\n{json.dumps(data.data, indent=2, default=str)}",
            temperature=0.3,
            max_tokens=4096,
        )

        # Parse sections from markdown
        sections: List[ReportSection] = []
        current_heading = "Introduction"
        current_content: list[str] = []

        for line in report_text.split("\n"):
            if line.startswith("## ") or line.startswith("# "):
                if current_content:
                    sections.append(ReportSection(heading=current_heading, content="\n".join(current_content).strip()))
                current_heading = line.lstrip("#").strip()
                current_content = []
            else:
                current_content.append(line)

        if current_content:
            sections.append(ReportSection(heading=current_heading, content="\n".join(current_content).strip()))

    except Exception as e:
        report_text = f"Report generation failed: {str(e)}"
        sections = [ReportSection(heading="Error", content=report_text)]

    return ReportResponse(
        id=str(uuid4()),
        title=data.title,
        template_type=data.template_type,
        sections=sections,
        markdown_content=report_text,
        ai_provider=f"{provider_name} ({model_name})",
        generated_at=datetime.now(timezone.utc).isoformat(),
        status="generated",
    )


@router.get("/templates")
async def list_templates() -> dict:
    """List available report templates."""
    return {
        "templates": [
            {"id": "incident_report", "name": "Incident Report", "description": "Full technical incident report with timeline, analysis, and recommendations"},
            {"id": "executive_summary", "name": "Executive Summary", "description": "1-page C-suite summary — no jargon, business impact focus"},
            {"id": "purple_team", "name": "Purple Team Report", "description": "Attack simulation findings and detection gap analysis"},
            {"id": "pentest", "name": "Pentest Report", "description": "Penetration testing findings with risk ratings"},
        ]
    }
