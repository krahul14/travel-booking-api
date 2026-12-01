from pydantic import BaseModel, Field


class HotelOut(BaseModel):
    id: str
    name: str
    city: str
    address: str
    price: float = Field(..., ge=0)
    availability: int = Field(..., ge=0)
    rating: float = Field(..., ge=0, le=5)
    max_guests: int = Field(default=2, ge=1)
    amenities: list[str] = Field(default_factory=list)


class HotelCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    city: str = Field(..., min_length=2, max_length=100)
    address: str = Field(..., min_length=5, max_length=250)
    price: float = Field(..., gt=0)
    availability: int = Field(..., ge=0)
    rating: float = Field(..., ge=0, le=5)
    max_guests: int = Field(default=2, ge=1)
    amenities: list[str] = Field(default_factory=list)
