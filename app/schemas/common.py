from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated list response."""

    items: list[T]
    total: int
    page: int
    limit: int
    pages: int
    cache_hit: bool = False


class MessageResponse(BaseModel):
    """Simple message response."""

    message: str
