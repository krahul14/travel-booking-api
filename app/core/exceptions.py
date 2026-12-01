from bson import ObjectId
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


def parse_object_id(value: str, label: str = "ID") -> ObjectId:
    """Validate and convert a string into a MongoDB ObjectId."""
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} format",
        )
    return ObjectId(value)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return a clean JSON 500 response for unexpected server errors."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred."},
    )
