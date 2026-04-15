"""Business logic for Detection Rule Generator — AI-powered rule generation + conversion."""

import logging
import re
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai.router import AIRouter
from ai.prompts.rules import RULE_GENERATION_PROMPT, RULE_CONVERSION_PROMPT
from modules.rules.models import DetectionRule
from modules.rules.schemas import RuleGenerateRequest, RuleResponse

logger = logging.getLogger(__name__)

# Supported output formats
SUPPORTED_FORMATS = {"sigma", "yara_l", "kql", "spl", "eql"}

FORMAT_LABELS = {
    "sigma": "Sigma",
    "yara_l": "YARA-L 2.0 (Google SecOps)",
    "kql": "KQL (Microsoft Sentinel)",
    "spl": "SPL (Splunk)",
    "eql": "EQL (Elastic)",
}


def _extract_yaml_from_response(text: str) -> str:
    """Extract YAML content from AI response, stripping code fences."""
    # Strip markdown code fences
    match = re.search(r"```(?:yaml|yml)?\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # If no fences, try to find YAML-like content (starts with 'title:')
    match = re.search(r"(title:.*)", text, re.DOTALL)
    if match:
        return match.group(1).strip()

    return text.strip()


def _extract_code_from_response(text: str) -> str:
    """Extract code from AI response, stripping markdown fences."""
    match = re.search(r"```\w*\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


def _basic_sigma_validation(yaml_text: str) -> list[str]:
    """Basic validation of Sigma rule YAML structure."""
    errors = []

    required_fields = ["title", "logsource", "detection"]
    for field in required_fields:
        if f"{field}:" not in yaml_text:
            errors.append(f"Missing required field: {field}")

    if "condition:" not in yaml_text and "detection:" in yaml_text:
        errors.append("Detection block should contain a 'condition' field")

    return errors


class RuleService:
    def __init__(self, db: AsyncSession, ai_router: AIRouter):
        self.db = db
        self.ai_router = ai_router

    async def generate_rule(self, request: RuleGenerateRequest) -> DetectionRule:
        """Generate a Sigma detection rule from a threat description using AI, then convert to requested formats."""

        # 1. Generate Sigma rule via AI
        provider, provider_name, model_name = await self.ai_router.route("rule_generate")
        logger.info("Generating rule with %s (%s)", provider_name, model_name)

        sigma_yaml = await self._generate_sigma(provider, request.description)

        # 2. Validate Sigma output
        validation_errors = _basic_sigma_validation(sigma_yaml)
        if validation_errors:
            logger.warning("Sigma validation warnings: %s", validation_errors)

        # 3. Convert to additional formats in parallel
        formats_to_convert = [f for f in request.formats if f != "sigma" and f in SUPPORTED_FORMATS]
        conversions: Dict[str, str] = {}

        for fmt in formats_to_convert:
            try:
                converted = await self._convert_rule(provider, sigma_yaml, fmt)
                conversions[fmt] = converted
            except Exception as e:
                logger.error("Failed to convert to %s: %s", fmt, e)
                conversions[fmt] = f"# Conversion failed: {str(e)}"

        # 4. Determine severity and MITRE techniques from the Sigma rule
        severity = request.severity or self._extract_severity(sigma_yaml)
        mitre_techniques = request.mitre_techniques or self._extract_mitre_tags(sigma_yaml)

        # 5. Extract title from generated Sigma
        title = self._extract_title(sigma_yaml) or f"Rule: {request.description[:100]}"

        # 6. Persist
        rule = DetectionRule(
            title=title,
            description=request.description,
            sigma_yaml=sigma_yaml,
            conversions=conversions,
            mitre_techniques=mitre_techniques,
            severity=severity,
            tags=["ai-generated", f"provider:{provider_name}"],
        )
        self.db.add(rule)
        await self.db.flush()

        return rule

    async def _generate_sigma(self, provider, description: str) -> str:
        """Generate a Sigma rule from description using AI."""
        result = await provider.complete(
            system_prompt=RULE_GENERATION_PROMPT,
            user_message=description,
            temperature=0.2,
            max_tokens=2048,
        )
        return _extract_yaml_from_response(result)

    async def _convert_rule(self, provider, sigma_yaml: str, target_format: str) -> str:
        """Convert a Sigma rule to another detection format using AI."""
        prompt = RULE_CONVERSION_PROMPT.format(
            target_format=FORMAT_LABELS.get(target_format, target_format),
            sigma_yaml=sigma_yaml,
        )
        result = await provider.complete(
            system_prompt="You are a detection engineering expert. Convert detection rules between formats accurately.",
            user_message=prompt,
            temperature=0.1,
            max_tokens=2048,
        )
        return _extract_code_from_response(result)

    def _extract_severity(self, sigma_yaml: str) -> str:
        """Extract severity/level from Sigma YAML."""
        match = re.search(r"level:\s*(\w+)", sigma_yaml)
        if match:
            return match.group(1).lower()
        return "medium"

    def _extract_mitre_tags(self, sigma_yaml: str) -> List[str]:
        """Extract MITRE ATT&CK tags from Sigma YAML."""
        tags = re.findall(r"attack\.(t\d{4}(?:\.\d{3})?)", sigma_yaml, re.IGNORECASE)
        return [f"T{t[1:]}" if t.startswith("t") else t for t in tags]

    def _extract_title(self, sigma_yaml: str) -> Optional[str]:
        """Extract title from Sigma YAML."""
        match = re.search(r"title:\s*(.+)", sigma_yaml)
        if match:
            return match.group(1).strip().strip("'\"")
        return None

    async def list_rules(self, limit: int = 50, offset: int = 0) -> list[DetectionRule]:
        """List all saved detection rules."""
        stmt = (
            select(DetectionRule)
            .order_by(DetectionRule.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_rule(self, rule_id) -> Optional[DetectionRule]:
        return await self.db.get(DetectionRule, rule_id)

    async def delete_rule(self, rule_id) -> None:
        rule = await self.db.get(DetectionRule, rule_id)
        if rule is None:
            raise ValueError(f"Rule {rule_id} not found")
        await self.db.delete(rule)
        await self.db.flush()
