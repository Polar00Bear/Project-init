"""Health check endpoints."""

from fastapi import APIRouter, Depends

from app.schemas.health import HealthResponse
from app.services.health_service import HealthService

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(
    service: HealthService = Depends(HealthService),  # noqa: B008 - FastAPI DI convention
) -> HealthResponse:
    return await service.get_status()