import math
from datetime import date, datetime, time, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as aioredis

from app.core.database import get_db
from app.core.exceptions import parse_object_id
from app.core.redis_cache import cache_get, cache_set, get_redis
from app.schemas.common import PaginatedResponse
from app.schemas.flight import FlightOut

router = APIRouter(prefix="/flights", tags=["Flights"])


def _serialize_flight(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "airline": doc["airline"],
        "flight_number": doc["flight_number"],
        "source": doc["source"],
        "destination": doc["destination"],
        "departure_time": doc["departure_time"],
        "arrival_time": doc["arrival_time"],
        "price": doc["price"],
        "availability": doc["availability"],
        "rating": doc.get("rating", 4.0),
    }


@router.get("", response_model=PaginatedResponse[FlightOut])
async def search_flights(
    source: str | None = Query(default=None),
    destination: str | None = Query(default=None),
    departure_date: date | None = Query(default=None),
    return_date: date | None = Query(default=None),
    passengers: int = Query(default=1, ge=1),
    airline: str | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    sort_by: str = Query(default="price", pattern="^(price|departure_time|rating)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Search available flights with filtering, sorting, pagination, and Redis caching."""
    if departure_date and return_date and return_date < departure_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="return_date cannot be earlier than departure_date.",
        )

    cache_key = (
        f"flights:search:{source}:{destination}:{departure_date}:{return_date}:"
        f"{passengers}:{airline}:{min_price}:{max_price}:{sort_by}:{sort_order}:{page}:{limit}"
    )
    cached = await cache_get(redis_client, cache_key)
    if cached is not None:
        cached["cache_hit"] = True
        return cached

    query: dict = {"availability": {"$gte": passengers}}
    if source:
        query["source"] = {"$regex": source, "$options": "i"}
    if destination:
        query["destination"] = {"$regex": destination, "$options": "i"}
    if airline:
        query["airline"] = {"$regex": airline, "$options": "i"}
    if departure_date:
        start_dt = datetime.combine(departure_date, time.min, tzinfo=timezone.utc)
        end_dt = datetime.combine(departure_date, time.max, tzinfo=timezone.utc)
        query["departure_time"] = {"$gte": start_dt, "$lte": end_dt}
    if min_price is not None or max_price is not None:
        price_filter: dict = {}
        if min_price is not None:
            price_filter["$gte"] = min_price
        if max_price is not None:
            price_filter["$lte"] = max_price
        query["price"] = price_filter

    sort_dir = 1 if sort_order == "asc" else -1
    total = await db.flights.count_documents(query)
    skip = (page - 1) * limit
    cursor = db.flights.find(query).sort(sort_by, sort_dir).skip(skip).limit(limit)
    items = [_serialize_flight(doc) async for doc in cursor]

    response_data = {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": max(1, math.ceil(total / limit)) if total else 1,
        "cache_hit": False,
    }
    await cache_set(redis_client, cache_key, response_data)
    return response_data


@router.get("/{flight_id}", response_model=FlightOut)
async def get_flight(
    flight_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Retrieve a single flight by ID (cached in Redis)."""
    cache_key = f"flights:detail:{flight_id}"
    cached = await cache_get(redis_client, cache_key)
    if cached is not None:
        return cached

    oid = parse_object_id(flight_id, "flight ID")
    doc = await db.flights.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flight not found.")

    serialized = _serialize_flight(doc)
    await cache_set(redis_client, cache_key, serialized)
    return serialized
