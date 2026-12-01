import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_booking_lifecycle(client: AsyncClient, auth_headers: dict[str, str]):
    hotels_resp = await client.get("/hotels?city=Paris")
    hotel_id = hotels_resp.json()["items"][0]["id"]

    # Create booking
    create_resp = await client.post(
        "/bookings",
        headers=auth_headers,
        json={
            "booking_type": "hotel",
            "item_id": hotel_id,
            "travel_date": "2027-05-10",
            "return_date": "2027-05-15",
            "passengers": [{"full_name": "Alice Traveler", "age": 29}],
            "room_type": "Deluxe Suite",
        },
    )
    assert create_resp.status_code == 201
    booking = create_resp.json()
    booking_id = booking["id"]
    assert booking["status"] == "Confirmed"
    assert booking["total_price"] == 280.0

    # List bookings
    list_resp = await client.get("/bookings?status=Confirmed", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Update booking
    update_resp = await client.put(
        f"/bookings/{booking_id}",
        headers=auth_headers,
        json={"room_type": "Presidential Suite"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["room_type"] == "Presidential Suite"

    # Cancel booking
    cancel_resp = await client.request(
        "DELETE",
        f"/bookings/{booking_id}",
        headers=auth_headers,
        json={"reason": "Change of travel plans"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "Cancelled"
    assert cancel_resp.json()["cancellation_reason"] == "Change of travel plans"
