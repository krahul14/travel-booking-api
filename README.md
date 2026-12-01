# TravelBooker API — Hotel & Flight Booking Management System

A production-style RESTful backend built with **FastAPI**, **MongoDB**, **Redis**, and **JWT Authentication** for searching hotels and flights, managing reservations, and tracking personal travel tasks.

## Features

- **User Authentication (JWT + bcrypt)**
  - Register, Login, Refresh Token, Logout (Redis token blacklist), and Profile (`/auth/me`)
- **Hotel & Flight Search**
  - Filter by city, dates, guests/passengers, price range, rating, source/destination, and airline
  - Sorting, pagination, and **Redis caching** (cache hit/miss with configurable TTL)
- **Booking Management**
  - Create hotel or flight bookings with automatic availability checks and price calculation
  - View bookings with status filtering (`Pending`, `Confirmed`, `Cancelled`, `Completed`) and pagination
  - Update travel dates, passengers, room/seat preferences, or status
  - Cancel bookings with reason tracking and automatic availability restoration
- **Booking Task Management (CRUD)**
  - Create, list, filter (by category/status), sort (by due date), update, and delete personal travel tasks

## Tech Stack

- **FastAPI** — Async web framework with automatic OpenAPI/Swagger docs
- **MongoDB (Motor)** — Async document database for users, hotels, flights, bookings, and tasks
- **Redis** — Caching search results/bookings and JWT logout blacklisting
- **Pydantic v2** — Request/response validation and environment configuration
- **Pytest + httpx + mongomock-motor + fakeredis** — Async integration test suite

## Project Structure

```text
.
├── app/
│   ├── api/routes/         # Auth, Hotels, Flights, Bookings, Tasks endpoints
│   ├── core/               # Config, MongoDB, Redis, JWT security, exception handlers
│   ├── schemas/            # Pydantic request/response models
│   ├── scripts/seed.py     # Sample hotels and flights seeder
│   └── main.py             # FastAPI app factory & lifespan
├── tests/                  # Async integration tests
├── .env.example            # Environment variables template
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Getting Started

### Option 1: Local Setup (`venv`)

1. **Create and activate virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Configure environment:**
   ```powershell
   copy .env.example .env
   ```
4. **Seed sample data (requires local MongoDB):**
   ```powershell
   python -m app.scripts.seed
   ```
5. **Run the server:**
   ```powershell
   uvicorn app.main:app --reload
   ```
   - API: `http://127.0.0.1:8000`
   - Swagger UI: `http://127.0.0.1:8000/docs`

### Option 2: Docker Compose

```powershell
docker compose up --build
```

## Running Tests

The test suite uses `mongomock-motor` and `fakeredis`, so no external database is required:

```powershell
.\venv\Scripts\pytest.exe -v
```

## API Endpoints

| Group | Endpoints |
| :--- | :--- |
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` |
| **Hotels** | `GET /hotels`, `GET /hotels/{id}` |
| **Flights** | `GET /flights`, `GET /flights/{id}` |
| **Bookings** | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`, `PUT /bookings/{id}`, `DELETE /bookings/{id}` |
| **Tasks** | `POST /tasks`, `GET /tasks`, `GET /tasks/{id}`, `PUT /tasks/{id}`, `DELETE /tasks/{id}` |
| **Health** | `GET /health` |
