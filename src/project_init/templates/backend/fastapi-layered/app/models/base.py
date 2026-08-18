"""Domain models."""

from pydantic import BaseModel


class DomainModel(BaseModel):
    """Base domain model placeholder."""

    id: int | None = None