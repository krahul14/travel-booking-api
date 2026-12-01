import math
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from motor.motor_asyncio import AsyncIOMotorDatabase
import redis.asyncio as aioredis

from app.core.database import get_db
from app.core.exceptions import parse_object_id
from app.core.redis_cache import cache_get, cache_set, get_redis
from app.schemas.common import PaginatedResponse
from app.schemas.hotel import HotelOut

router = APIRouter(prefix="/hotels", tags=["Hotels"])


def _serialize_hotel(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "city": doc["city"],
        "address": doc.get("address", ""),
        "price": doc["price"],
        "availability": doc["availability"],
        "rating": doc["rating"],
        "max_guests": doc.get("max_guests", 2),
        "amenities": doc.get("amenities", []),
    }


@router.get("", response_model=PaginatedResponse[HotelOut])
async def search_hotels(
    city: str | None = Query(default=None, description="Filter by city (case-insensitive)"),
    check_in: date | None = Query(default=None),
    check_out: date | None = Query(default=None),
    guests: int = Query(default=1, ge=1),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    sort_by: str = Query(default="price", pattern="^(price|rating|name)$"),
    sort_order: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Search available hotels with filtering, sorting, pagination, and Redis caching."""
    if check_in and check_out and check_out <= check_in:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="check_out must be after check_in.",
        )

    cache_key = (
        f"hotels:search:{city}:{check_in}:{check_out}:{guests}:"
        f"{min_price}:{max_price}:{min_rating}:{sort_by}:{sort_order}:{page}:{limit}"
    )
    cached = await cache_get(redis_client, cache_key)
    if cached is not None:
        cached["cache_hit"] = True
        return cached

    query: dict = {"availability": {"$gt": 0}, "max_guests": {"$gte": guests}}
    if city:
        query["city"] = {"$regex": city, "$options": "i"}
    if min_price is not None or max_price is not None:
        price_filter: dict = {}
        if min_price is not None:
            price_filter["$gte"] = min_price
        if max_price is not None:
            price_filter["$lte"] = max_price
        query["price"] = price_filter
    if min_rating is not None:
        query["rating"] = {"$gte": min_rating}

    sort_dir = 1 if sort_order == "asc" else -1
    total = await db.hotels.count_documents(query)
    skip = (page - 1) * limit
    cursor = db.hotels.find(query).sort(sort_by, sort_dir).skip(skip).limit(limit)
    items = [_serialize_hotel(doc) async for doc in cursor]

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


@router.get("/{hotel_id}", response_model=HotelOut)
async def get_hotel(
    hotel_id: str,
    db: AsyncIOMotorDatabase = Depends(get_db),
    redis_client: aioredis.Redis | None = Depends(get_redis),
):
    """Retrieve a single hotel by ID (cached in Redis)."""
    cache_key = f"hotels:detail:{hotel_id}"
    cached = await cache_get(redis_client, cache_key)
    if cached is not None:
        return cached

    oid = parse_object_id(hotel_id, "hotel ID")
    doc = await db.hotels.find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hotel not found.")

    serialized = _serialize_hotel(doc)
    await cache_set(redis_client, cache_key, serialized)
    return serialized
