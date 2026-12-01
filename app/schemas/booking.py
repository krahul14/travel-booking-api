from datetime import date, datetime
from enum import Enum
from pydantic import BaseModel, Field, model_validator


class BookingType(str, Enum):
    HOTEL = "hotel"
    FLIGHT = "flight"


class BookingStatus(str, Enum):
    PENDING = "Pending"
    CONFIRMED = "Confirmed"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"


class PassengerDetail(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    age: int = Field(..., ge=0, le=120)
    passport_or_id: str | None = Field(default=None, max_length=50)


class BookingCreate(BaseModel):
    booking_type: BookingType
    item_id: str = Field(..., description="Hotel ID or Flight ID")
    travel_date: date
    return_date: date | None = None
    passengers: list[PassengerDetail] = Field(..., min_length=1)
    room_type: str | None = Field(default=None, max_length=50)
    seat_preference: str | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_dates(self) -> "BookingCreate":
        if self.return_date is not None and self.return_date < self.travel_date:
            raise ValueError("return_date cannot be earlier than travel_date")
        return self


class BookingUpdate(BaseModel):
    travel_date: date | None = None
    return_date: date | None = None
    passengers: list[PassengerDetail] | None = Field(default=None, min_length=1)
    room_type: str | None = Field(default=None, max_length=50)
    seat_preference: str | None = Field(default=None, max_length=50)
    status: BookingStatus | None = None


class BookingCancel(BaseModel):
    reason: str = Field(..., min_length=3, max_length=300)


class BookingOut(BaseModel):
    id: str
    user_id: str
    booking_type: BookingType
    item_id: str
    item_name: str
    travel_date: date
    return_date: date | None = None
    passengers: list[PassengerDetail]
    room_type: str | None = None
    seat_preference: str | None = None
    total_price: float
    status: BookingStatus
    cancellation_reason: str | None = None
    booking_date: datetime
    updated_at: datetime
