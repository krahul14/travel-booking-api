"""Seed sample hotels and flights into MongoDB for local development."""

import asyncio
from datetime import datetime, timedelta, timezone
from app.core.database import close_mongo_connection, connect_to_mongo, get_db


SAMPLE_HOTELS = [
    {
        "name": "Grand Paris Palace",
        "city": "Paris",
        "address": "12 Avenue des Champs-Élysées, Paris",
        "price": 280.0,
        "availability": 15,
        "rating": 4.8,
        "max_guests": 4,
        "amenities": ["WiFi", "Breakfast", "Spa", "Pool"],
    },
    {
        "name": "Seine Boutique Hotel",
        "city": "Paris",
        "address": "45 Rue de Rivoli, Paris",
        "price": 150.0,
        "availability": 10,
        "rating": 4.3,
        "max_guests": 2,
        "amenities": ["WiFi", "Breakfast"],
    },
    {
        "name": "Tokyo Sky Tower Hotel",
        "city": "Tokyo",
        "address": "1-1-2 Oshiage, Sumida-ku, Tokyo",
        "price": 220.0,
        "availability": 20,
        "rating": 4.7,
        "max_guests": 3,
        "amenities": ["WiFi", "Gym", "Restaurant"],
    },
    {
        "name": "Manhattan Central Inn",
        "city": "New York",
        "address": "350 5th Ave, New York, NY",
        "price": 310.0,
        "availability": 12,
        "rating": 4.5,
        "max_guests": 4,
        "amenities": ["WiFi", "Gym", "Concierge"],
    },
]


def _sample_flights() -> list[dict]:
    base = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=7)
    return [
        {
            "airline": "Air France",
            "flight_number": "AF-218",
            "source": "New York",
            "destination": "Paris",
            "departure_time": base,
            "arrival_time": base + timedelta(hours=7, minutes=30),
            "price": 650.0,
            "availability": 40,
            "rating": 4.6,
        },
        {
            "airline": "Delta Airlines",
            "flight_number": "DL-404",
            "source": "New York",
            "destination": "Paris",
            "departure_time": base + timedelta(hours=3),
            "arrival_time": base + timedelta(hours=10, minutes=45),
            "price": 590.0,
            "availability": 25,
            "rating": 4.4,
        },
        {
            "airline": "ANA",
            "flight_number": "NH-109",
            "source": "Los Angeles",
            "destination": "Tokyo",
            "departure_time": base + timedelta(days=1),
            "arrival_time": base + timedelta(days=1, hours=11, minutes=30),
            "price": 890.0,
            "availability": 30,
            "rating": 4.9,
        },
    ]


async def seed() -> None:
    await connect_to_mongo()
    db = get_db()
    if await db.hotels.count_documents({}) == 0:
        await db.hotels.insert_many(SAMPLE_HOTELS)
        print(f"Inserted {len(SAMPLE_HOTELS)} sample hotels.")
    if await db.flights.count_documents({}) == 0:
        flights = _sample_flights()
        await db.flights.insert_many(flights)
        print(f"Inserted {len(flights)} sample flights.")
    await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(seed())
