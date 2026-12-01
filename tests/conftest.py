from datetime import datetime, timedelta, timezone
import fakeredis.aioredis
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.core.database import get_db
from app.core.redis_cache import get_redis
from app.main import create_app


@pytest_asyncio.fixture
async def test_db():
    client = AsyncMongoMockClient()
    db = client["test_travel_booking_db"]
    # Seed sample hotel and flight
    await db.hotels.insert_many(
        [
            {
                "name": "Grand Paris Palace",
                "city": "Paris",
                "address": "12 Champs-Elysees",
                "price": 280.0,
                "availability": 5,
                "rating": 4.8,
                "max_guests": 4,
                "amenities": ["WiFi", "Spa"],
            },
            {
                "name": "Tokyo Sky Hotel",
                "city": "Tokyo",
                "address": "1-1 Oshiage",
                "price": 200.0,
                "availability": 10,
                "rating": 4.5,
                "max_guests": 2,
                "amenities": ["WiFi"],
            },
        ]
    )
    dep = datetime.now(timezone.utc) + timedelta(days=5)
    await db.flights.insert_many(
        [
            {
                "airline": "Air France",
                "flight_number": "AF-218",
                "source": "New York",
                "destination": "Paris",
                "departure_time": dep,
                "arrival_time": dep + timedelta(hours=7),
                "price": 650.0,
                "availability": 10,
                "rating": 4.6,
            }
        ]
    )
    return db


@pytest_asyncio.fixture
async def test_redis():
    redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    yield redis_client
    await redis_client.aclose()


@pytest_asyncio.fixture
async def client(test_db, test_redis):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: test_db
    app.dependency_overrides[get_redis] = lambda: test_redis

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/auth/register",
        json={
            "name": "Alice Traveler",
            "email": "alice@example.com",
            "password": "securepassword123",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
