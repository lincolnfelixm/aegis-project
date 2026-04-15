"""API routes for Alert Triage module."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from ai.router import get_ai_router, AIRouter
from modules.triage.schemas import (
    AlertCreate,
    AlertResponse,
    TriageFeedback,
    TriageResultResponse,
)
from modules.triage.service import TriageService

router = APIRouter(prefix="/triage", tags=["Alert Triage"])


def get_service(
    db: AsyncSession = Depends(get_db),
    ai_router: AIRouter = Depends(get_ai_router),
) -> TriageService:
    return TriageService(db=db, ai_router=ai_router)


@router.post("/alerts", response_model=AlertResponse, status_code=201)
async def create_alert(data: AlertCreate, service: TriageService = Depends(get_service)):
    """Submit a new alert (without triggering triage)."""
    alert = await service.create_alert(data)
    return alert


@router.post("/alerts/triage", response_model=TriageResultResponse, status_code=201)
async def create_and_triage(data: AlertCreate, service: TriageService = Depends(get_service)):
    """Submit a new alert AND immediately run AI triage on it (convenience endpoint)."""
    try:
        _alert, result = await service.create_and_triage(data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Triage failed: {str(e)}")


@router.post("/alerts/{alert_id}/triage", response_model=TriageResultResponse)
async def triage_alert(alert_id: UUID, service: TriageService = Depends(get_service)):
    """Run AI-powered triage on an existing alert."""
    try:
        result = await service.triage_alert(alert_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/alerts", response_model=List[AlertResponse])
async def list_alerts(
    limit: int = 50,
    offset: int = 0,
    service: TriageService = Depends(get_service),
):
    """List all alerts with triage results."""
    alerts = await service.list_alerts(limit=limit, offset=offset)
    return alerts


@router.get("/alerts/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: UUID, service: TriageService = Depends(get_service)):
    """Get a single alert with its triage results."""
    alert = await service.get_alert(alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/results/{triage_id}/feedback", response_model=TriageResultResponse)
async def submit_feedback(
    triage_id: UUID,
    data: TriageFeedback,
    service: TriageService = Depends(get_service),
):
    """Submit analyst feedback on a triage result."""
    try:
        result = await service.submit_feedback(triage_id, data.feedback)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
