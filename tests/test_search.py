import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_hotel_search_and_redis_cache(client: AsyncClient):
    # First request -> cache miss
    resp1 = await client.get("/hotels?city=Paris&guests=2")
    assert resp1.status_code == 200
    body1 = resp1.json()
    assert body1["total"] == 1
    assert body1["items"][0]["name"] == "Grand Paris Palace"
    assert body1["cache_hit"] is False

    # Second identical request -> cache hit
    resp2 = await client.get("/hotels?city=Paris&guests=2")
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["cache_hit"] is True
    assert body2["items"][0]["id"] == body1["items"][0]["id"]


@pytest.mark.asyncio
async def test_flight_search_and_detail(client: AsyncClient):
    resp = await client.get("/flights?source=New%20York&destination=Paris")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    flight_id = body["items"][0]["id"]

    detail = await client.get(f"/flights/{flight_id}")
    assert detail.status_code == 200
    assert detail.json()["airline"] == "Air France"
