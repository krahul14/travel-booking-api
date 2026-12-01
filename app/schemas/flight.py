from datetime import datetime
from pydantic import BaseModel, Field


class FlightOut(BaseModel):
    id: str
    airline: str
    flight_number: str
    source: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    price: float = Field(..., ge=0)
    availability: int = Field(..., ge=0)
    rating: float = Field(default=4.0, ge=0, le=5)


class FlightCreate(BaseModel):
    airline: str = Field(..., min_length=2, max_length=100)
    flight_number: str = Field(..., min_length=2, max_length=20)
    source: str = Field(..., min_length=2, max_length=100)
    destination: str = Field(..., min_length=2, max_length=100)
    departure_time: datetime
    arrival_time: datetime
    price: float = Field(..., gt=0)
    availability: int = Field(..., ge=0)
    rating: float = Field(default=4.0, ge=0, le=5)
