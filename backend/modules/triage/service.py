"""Business logic for Alert Triage — orchestrates AI analysis + sub-agent enrichment."""

import json
import logging
import re
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from modules.triage.models import Alert, TriageResult
from modules.triage.schemas import AlertCreate, TriageOutput, FiveW2H, ActionPlan, MITREMapping
from ai.router import AIRouter
from ai.prompts.triage import TRIAGE_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def _extract_json_from_response(text: str) -> dict:
    """Extract JSON from AI response, handling markdown fences and extra text."""
    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try extracting from markdown code fence
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try finding first { ... } block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not extract JSON from AI response: {text[:200]}...")


class TriageService:
    def __init__(self, db: AsyncSession, ai_router: AIRouter):
        self.db = db
        self.ai_router = ai_router

    async def create_alert(self, data: AlertCreate) -> Alert:
        """Persist a new alert."""
        alert = Alert(
            raw_data=data.raw_data,
            source=data.source,
            title=data.title,
        )
        self.db.add(alert)
        await self.db.flush()
        return alert

    async def create_and_triage(self, data: AlertCreate) -> tuple[Alert, TriageResult]:
        """Create an alert and immediately triage it (convenience method)."""
        alert = await self.create_alert(data)
        result = await self.triage_alert(alert.id)
        return alert, result

    async def triage_alert(self, alert_id: UUID) -> TriageResult:
        """Run AI triage on an existing alert, with sub-agent enrichment."""
        alert = await self.db.get(Alert, alert_id)
        if alert is None:
            raise ValueError(f"Alert {alert_id} not found")

        # Get AI provider via smart routing
        provider, provider_name, model_name = await self.ai_router.route("triage")
        logger.info("Triaging alert %s with %s (%s)", alert_id, provider_name, model_name)

        # Build enriched context for the AI
        alert_context = json.dumps(alert.raw_data, default=str, indent=2)

        # Call AI for triage analysis
        try:
            result_text = await provider.complete(
                system_prompt=TRIAGE_SYSTEM_PROMPT,
                user_message=alert_context,
                temperature=0.2,
                max_tokens=4096,
            )

            result_data = _extract_json_from_response(result_text)
            triage_output = self._parse_triage_output(result_data)

        except Exception as e:
            logger.error("AI triage failed for alert %s: %s", alert_id, e)
            triage_output = TriageOutput(
                analise_tecnica=f"AI analysis failed: {str(e)}. Manual review required.",
                five_w2h=FiveW2H(),
                iocs=[],
                mitre_mapping=[],
                risk_score=50,
                severity="P3",
                decisao="Requer Investigação",
                plano_acao=ActionPlan(
                    n1="Escalate for manual review — AI analysis was unavailable",
                    n2="Perform manual log analysis and IoC extraction",
                    n3="Review AI provider configuration and connectivity",
                ),
            )

        # Persist triage result
        triage_result = TriageResult(
            alert_id=alert_id,
            ai_provider=provider_name,
            model_used=model_name,
            result=triage_output.model_dump(),
        )
        self.db.add(triage_result)
        await self.db.flush()

        return triage_result

    def _parse_triage_output(self, data: dict) -> TriageOutput:
        """Parse AI response into structured TriageOutput, handling field variations."""
        # Handle 5W2H field name variations
        five_w2h_raw = data.get("five_w2h") or data.get("5w2h") or {}
        five_w2h = FiveW2H(
            what=five_w2h_raw.get("what", ""),
            when=five_w2h_raw.get("when", ""),
            where=five_w2h_raw.get("where", ""),
            who=five_w2h_raw.get("who", ""),
            why=five_w2h_raw.get("why", ""),
            how=five_w2h_raw.get("how", ""),
            how_much=five_w2h_raw.get("how_much", ""),
        )

        # Parse MITRE mappings
        mitre_raw = data.get("mitre_mapping", [])
        mitre_mapping = []
        for m in mitre_raw:
            try:
                mitre_mapping.append(MITREMapping(
                    technique=m.get("technique", ""),
                    name=m.get("name", ""),
                    confidence=float(m.get("confidence", 0.5)),
                ))
            except (ValueError, TypeError):
                continue

        # Parse action plan
        plano_raw = data.get("plano_acao", {})
        plano_acao = ActionPlan(
            n1=plano_raw.get("n1", ""),
            n2=plano_raw.get("n2", ""),
            n3=plano_raw.get("n3", ""),
        )

        # Clamp risk score
        risk_score = data.get("risk_score", 50)
        try:
            risk_score = max(0, min(100, int(risk_score)))
        except (ValueError, TypeError):
            risk_score = 50

        # Validate severity
        severity = data.get("severity", "P3")
        if severity not in ("P1", "P2", "P3", "P4"):
            # Try to infer from risk score
            if risk_score >= 75:
                severity = "P1"
            elif risk_score >= 50:
                severity = "P2"
            elif risk_score >= 25:
                severity = "P3"
            else:
                severity = "P4"

        return TriageOutput(
            analise_tecnica=data.get("analise_tecnica", "Analysis unavailable"),
            five_w2h=five_w2h,
            iocs=data.get("iocs", []),
            mitre_mapping=mitre_mapping,
            risk_score=risk_score,
            severity=severity,
            decisao=data.get("decisao", "Requer Investigação"),
            plano_acao=plano_acao,
        )

    async def submit_feedback(self, triage_id: UUID, feedback: str) -> TriageResult:
        """Submit analyst feedback on a triage result."""
        result = await self.db.get(TriageResult, triage_id)
        if result is None:
            raise ValueError(f"TriageResult {triage_id} not found")
        result.analyst_feedback = feedback
        await self.db.flush()
        return result

    async def list_alerts(self, limit: int = 50, offset: int = 0):
        """List alerts with their triage results."""
        stmt = (
            select(Alert)
            .options(selectinload(Alert.triage_results))
            .order_by(Alert.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_alert(self, alert_id: UUID) -> Optional[Alert]:
        """Get a single alert with triage results."""
        stmt = (
            select(Alert)
            .options(selectinload(Alert.triage_results))
            .where(Alert.id == alert_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
