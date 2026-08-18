"""Business logic."""

from app.repositories.health_repository import HealthRepository
from app.schemas.health import HealthResponse


class HealthService:
    """Service responsible for health reporting."""

    def __init__(self) -> None:
        self.repository = HealthRepository()

    async def get_status(self) -> HealthResponse:
        return HealthResponse(status="ok", repository=self.repository.reachable())