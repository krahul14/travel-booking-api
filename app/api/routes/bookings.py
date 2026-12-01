import math
from datetime import datetime, timezone
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as aioredis

from app.core.database import get_db
from app.core.exceptions import parse_object_id
from app.core.redis_cache import cache_delete, cache_get, cache_set, get_redis
from app.core.security import get_current_user
from app.schemas.booking import (
    BookingCancel,
    BookingCreate,
    BookingOut,
    BookingStatus,
    BookingType,
    BookingUpdate,
)
from app.schemas.common import PaginatedResponse

router = APIRouter(prefix="/bookings", tags=["Bookings"])


def _serialize_booking(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "user_id": doc["user_id"],
        "booking_type": doc["booking_type"],
        "item_id": doc["item_id"],
        "item_name": doc["item_name"],
        "travel_date": doc["travel_date"],
        "return_date": doc.get("return_date"),
        "passengers": doc["passengers"],
        "room_type": doc.get("room_type"),
        "seat_preference": doc.get("seat_preference"),
        "total_price": doc["total_price"],
        "status": doc["status"],
        "cancellation_reason": doc.get("cancellation_reason"),
        "booking_date": doc["booking_date"],
        "updated_at": doc["updated_at"],
    }


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def create_booking(
    payload: BookingCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Create a new hotel or flight booking for the authenticated user."""
    item_oid = parse_object_id(payload.item_id, f"{payload.booking_type.value} ID")
    collection = db.hotels if payload.booking_type == BookingType.HOTEL else db.flights

    item = await collection.find_one({"_id": item_oid})
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{payload.booking_type.value.capitalize()} not found.",
        )

    passenger_count = len(payload.passengers)
    if item.get("availability", 0) < passenger_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Insufficient availability for the requested number of guests/passengers.",
        )

    await collection.update_one(
        {"_id": item_oid},
        {"$inc": {"availability": -passenger_count}},
    )

    now = datetime.now(timezone.utc)
    item_name = (
        item["name"]
        if payload.booking_type == BookingType.HOTEL
        else f"{item['airline']} {item['flight_number']}"
    )
    total_price = round(float(item["price"]) * passenger_count, 2)

    booking_doc = {
        "user_id": current_user["id"],
        "booking_type": payload.booking_type.value,
        "item_id": payload.item_id,
        "item_name": item_name,
        "travel_date": payload.travel_date.isoformat(),
        "return_date": payload.return_date.isoformat() if payload.return_date else None,
        "passengers": [p.model_dump() for p in payload.passengers],
        "room_type": payload.room_type,
        "seat_preference": payload.seat_preference,
        "total_price": total_price,
        "status": BookingStatus.CONFIRMED.value,
        "cancellation_reason": None,
        "booking_date": now,
        "updated_at": now,
    }
    result = await db.bookings.insert_one(booking_doc)
    booking_doc["_id"] = result.inserted_id

    await cache_delete(redis_client, f"bookings:user:{current_user['id']}:all:1:10")
    return _serialize_booking(booking_doc)


@router.get("", response_model=PaginatedResponse[BookingOut])
async def list_bookings(
    status_filter: BookingStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """List bookings for the authenticated user with optional status filtering and pagination."""
    status_key = status_filter.value if status_filter else "all"
    cache_key = f"bookings:user:{current_user['id']}:{status_key}:{page}:{limit}"
    cached = await cache_get(redis_client, cache_key)
    if cached is not None:
        cached["cache_hit"] = True
        return cached

    query: dict = {"user_id": current_user["id"]}
    if status_filter is not None:
        query["status"] = status_filter.value

    total = await db.bookings.count_documents(query)
    skip = (page - 1) * limit
    cursor = db.bookings.find(query).sort("booking_date", -1).skip(skip).limit(limit)
    items = [_serialize_booking(doc) async for doc in cursor]

    response_data = {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, math.ceil(total / limit)) if total else 1,
        "cache_hit": False,
    }
    await cache_set(redis_client, cache_key, response_data, ttl_seconds=60)
    return response_data


@router.get("/{booking_id}", response_model=BookingOut)
async def get_booking(
    booking_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Retrieve a specific booking by ID for the authenticated user."""
    oid = parse_object_id(booking_id, "booking ID")
    doc = await db.bookings.find_one({"_id": oid, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    return _serialize_booking(doc)


@router.put("/{booking_id}", response_model=BookingOut)
async def update_booking(
    booking_id: str,
    payload: BookingUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Update travel dates, passenger details, room/seat preferences, or status."""
    oid = parse_object_id(booking_id, "booking ID")
    existing = await db.bookings.find_one({"_id": oid, "user_id": current_user["id"]})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if existing["status"] == BookingStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cancelled bookings cannot be modified.",
        )

    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if payload.travel_date is not None:
        updates["travel_date"] = payload.travel_date.isoformat()
    if payload.return_date is not None:
        updates["return_date"] = payload.return_date.isoformat()
    if payload.passengers is not None:
        updates["passengers"] = [p.model_dump() for p in payload.passengers]
    if payload.room_type is not None:
        updates["room_type"] = payload.room_type
    if payload.seat_preference is not None:
        updates["seat_preference"] = payload.seat_preference
    if payload.status is not None:
        updates["status"] = payload.status.value

    await db.bookings.update_one({"_id": oid}, {"$set": updates})
    updated = await db.bookings.find_one({"_id": oid})
    await cache_delete(redis_client, f"bookings:user:{current_user['id']}:all:1:10")
    return _serialize_booking(updated)


@router.delete("/{booking_id}", response_model=BookingOut)
async def cancel_booking(
    booking_id: str,
    payload: BookingCancel | None = Body(default=None),
    reason: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Cancel a booking, record the cancellation reason, and restore availability."""
    oid = parse_object_id(booking_id, "booking ID")
    existing = await db.bookings.find_one({"_id": oid, "user_id": current_user["id"]})
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    if existing["status"] == BookingStatus.CANCELLED.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Booking is already cancelled.",
        )

    cancel_reason = (
        payload.reason if payload is not None else (reason or "Cancelled by user")
    )
    now = datetime.now(timezone.utc)
    await db.bookings.update_one(
        {"_id": oid},
        {
            "$set": {
                "status": BookingStatus.CANCELLED.value,
                "cancellation_reason": cancel_reason,
                "updated_at": now,
            }
        },
    )

    # Restore availability
    item_oid = parse_object_id(existing["item_id"], "item ID")
    collection = (
        db.hotels if existing["booking_type"] == BookingType.HOTEL.value else db.flights
    )
    await collection.update_one(
        {"_id": item_oid},
        {"$inc": {"availability": len(existing.get("passengers", []))}},
    )

    updated = await db.bookings.find_one({"_id": oid})
    await cache_delete(redis_client, f"bookings:user:{current_user['id']}:all:1:10")
    return _serialize_booking(updated)
