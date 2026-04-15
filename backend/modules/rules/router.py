"""API routes for Detection Rule Generator module."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from ai.router import get_ai_router, AIRouter
from modules.rules.schemas import RuleGenerateRequest, RuleResponse
from modules.rules.service import RuleService

router = APIRouter(prefix="/rules", tags=["Detection Rules"])


def get_service(
    db: AsyncSession = Depends(get_db),
    ai_router: AIRouter = Depends(get_ai_router),
) -> RuleService:
    return RuleService(db=db, ai_router=ai_router)


@router.post("/generate", response_model=RuleResponse, status_code=201)
async def generate_rule(
    data: RuleGenerateRequest,
    service: RuleService = Depends(get_service),
):
    """Generate a detection rule from a threat description using AI."""
    try:
        rule = await service.generate_rule(data)
        return rule
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rule generation failed: {str(e)}")


@router.get("/", response_model=List[RuleResponse])
async def list_rules(
    limit: int = 50,
    offset: int = 0,
    service: RuleService = Depends(get_service),
):
    """List all saved detection rules."""
    rules = await service.list_rules(limit=limit, offset=offset)
    return rules


@router.get("/{rule_id}", response_model=RuleResponse)
async def get_rule(rule_id: UUID, service: RuleService = Depends(get_service)):
    """Get a single detection rule."""
    rule = await service.get_rule(rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.delete("/{rule_id}", status_code=204)
async def delete_rule(rule_id: UUID, service: RuleService = Depends(get_service)):
    """Delete a detection rule from the library."""
    try:
        await service.delete_rule(rule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
