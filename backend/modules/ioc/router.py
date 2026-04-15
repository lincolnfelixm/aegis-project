"""API routes for IoC Enrichment module."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from modules.ioc.schemas import IoCBulkRequest, IoCRequest, IoCResponse
from modules.ioc.service import IoCService

router = APIRouter(prefix="/ioc", tags=["IoC Enrichment"])


def get_service(db: AsyncSession = Depends(get_db)) -> IoCService:
    return IoCService(db=db)


@router.post("/enrich", response_model=IoCResponse)
async def enrich_ioc(data: IoCRequest, service: IoCService = Depends(get_service)):
    """Enrich a single indicator of compromise."""
    return await service.enrich(data)


@router.post("/enrich/bulk", response_model=List[IoCResponse])
async def enrich_bulk(data: IoCBulkRequest, db: AsyncSession = Depends(get_db)):
    """Enrich multiple IoCs in a single request."""
    results = []
    for indicator in data.indicators:
        try:
            service = IoCService(db=db)
            result = await service.enrich(indicator)
            await db.commit()
            results.append(result)
        except Exception as e:
            await db.rollback()
            results.append(
                IoCResponse(
                    id="00000000-0000-0000-0000-000000000000",
                    indicator_type=indicator.type or "unknown",
                    indicator_value=indicator.value,
                    confidence_score=0.0,
                    sources=[],
                    enrichment_data={"error": str(e)},
                    created_at="2024-01-01T00:00:00Z",
                )
            )
    return results
