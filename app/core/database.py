from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_to_mongo() -> None:
    """Initialize MongoDB client and ensure required indexes exist."""
    global _client, _db
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    _db = _client[settings.MONGODB_DB_NAME]

    # Create indexes for common queries
    await _db.users.create_index("email", unique=True)
    await _db.hotels.create_index([("city", 1), ("price", 1), ("rating", -1)])
    await _db.flights.create_index([("source", 1), ("destination", 1), ("price", 1)])
    await _db.bookings.create_index([("user_id", 1), ("status", 1), ("created_at", -1)])
    await _db.tasks.create_index([("user_id", 1), ("status", 1), ("due_date", 1)])


async def close_mongo_connection() -> None:
    """Close MongoDB client connection."""
    global _client, _db
    if _client is not None:
        _client.close()
        _client = None
        _db = None


def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency returning the active MongoDB database."""
    if _db is None:
        raise RuntimeError("Database is not initialized. Call connect_to_mongo() first.")
    return _db
