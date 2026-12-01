from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, bookings, flights, hotels, tasks
from app.core.config import get_settings
from app.core.database import close_mongo_connection, connect_to_mongo
from app.core.exceptions import unhandled_exception_handler
from app.core.redis_cache import close_redis_connection, connect_to_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup and shutdown of MongoDB and Redis connections."""
    await connect_to_mongo()
    await connect_to_redis()
    try:
        yield
    finally:
        await close_redis_connection()
        await close_mongo_connection()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description="Scalable Hotel & Flight Booking Management System with FastAPI, MongoDB, Redis, and JWT.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(Exception, unhandled_exception_handler)

    app.include_router(auth.router)
    app.include_router(hotels.router)
    app.include_router(flights.router)
    app.include_router(bookings.router)
    app.include_router(tasks.router)

    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "healthy", "service": settings.APP_NAME}

    return app


app = create_app()
