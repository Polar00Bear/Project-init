"""Pydantic schemas."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    repository: bool = True