# 🏷️ Real-Time Auction Platform

A production-ready auction platform built with **FastAPI**, **PostgreSQL**, **Redis**, and **WebSockets**.

---

## 📋 Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start (Local)](#quick-start-local)
- [Quick Start (Docker)](#quick-start-docker)
- [Environment Variables](#environment-variables)
- [API Documentation](#api-documentation)
- [WebSocket Guide](#websocket-guide)
- [Running Tests](#running-tests)
- [Database Schema](#database-schema)

---

## ✅ Features

| Feature | Status |
|---|---|
| JWT Authentication (Register/Login) | ✅ |
| Role-based access (Admin / User) | ✅ |
| Auction CRUD (Create/View/Update/Cancel) | ✅ |
| Real-Time Bidding via WebSockets | ✅ |
| Auto Bidding System | ✅ |
| Bid Validation (no lower bids) | ✅ |
| Bid History | ✅ |
| Won Auctions history | ✅ |
| Search & Filter (title, category, status, price) | ✅ |
| Admin Analytics Dashboard | ✅ |
| Auto-complete auctions (APScheduler) | ✅ |
| Auction ending soon notifications | ✅ |
| Admin: Suspend auctions & users | ✅ |
| Redis caching layer | ✅ |
| Docker + Docker Compose | ✅ |
| Pytest test suite | ✅ |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI 0.111 |
| Language | Python 3.11+ |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Cache | Redis 7 |
| Auth | JWT (python-jose) |
| Real-Time | WebSockets (native FastAPI) |
| Scheduler | APScheduler |
| Testing | Pytest + pytest-asyncio + httpx |
| Containers | Docker + Docker Compose |

---

## 📁 Project Structure

```
auction-platform/
├── app/
│   ├── main.py                    # FastAPI app, lifespan, routes
│   ├── core/
│   │   ├── config.py              # Settings (pydantic-settings)
│   │   └── security.py            # JWT, password hashing
│   ├── db/
│   │   ├── database.py            # Async engine, session, Base
│   │   └── redis.py               # Redis client + cache helpers
│   ├── models/
│   │   ├── base.py                # BaseModel (UUID PK, timestamps)
│   │   ├── user.py                # User model
│   │   ├── auction.py             # Auction model + enums
│   │   └── bid.py                 # Bid, AuctionWinner, AutoBid
│   ├── schemas/
│   │   ├── user.py                # Pydantic user schemas
│   │   ├── auction.py             # Pydantic auction schemas
│   │   ├── bid.py                 # Pydantic bid schemas
│   │   └── analytics.py           # Analytics response schemas
│   ├── services/
│   │   ├── auction_service.py     # Auction business logic
│   │   ├── bid_service.py         # Bid logic + auto-bid
│   │   ├── analytics_service.py   # Analytics queries
│   │   └── scheduler.py           # APScheduler jobs
│   ├── websockets/
│   │   ├── manager.py             # Connection manager
│   │   └── auction_ws.py          # WebSocket handler
│   └── api/
│       ├── deps.py                # Auth dependencies
│       └── v1/
│           ├── router.py          # API router
│           └── endpoints/
│               ├── auth.py        # /auth/*
│               ├── auctions.py    # /auctions/*
│               ├── bids.py        # /bids/*
│               ├── analytics.py   # /analytics/*
│               └── users.py       # /users/*
├── tests/
│   ├── conftest.py                # Pytest fixtures (SQLite in-memory)
│   ├── test_auth.py
│   ├── test_auctions.py
│   ├── test_bids.py
│   └── test_analytics.py
├── alembic/                       # DB migrations
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── pytest.ini
├── seed.py                        # Sample data seeder
└── .env.example
```

---

## 🚀 Quick Start (Local)

### 1. Prerequisites
- Python 3.11+
- PostgreSQL 16 running locally
- Redis running locally (optional — app works without it)

### 2. Clone and set up

```bash
git clone <repo-url>
cd auction-platform

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 4. Create PostgreSQL database

```bash
psql -U postgres -c "CREATE USER auction_user WITH PASSWORD 'auction_pass';"
psql -U postgres -c "CREATE DATABASE auction_db OWNER auction_user;"
```

### 5. Seed sample data

```bash
python seed.py
```

### 6. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

Visit: http://localhost:8000/docs

---

## 🐳 Quick Start (Docker)

```bash
# Start all services (app + PostgreSQL + Redis)
docker compose up --build

# Seed the database (in another terminal)
docker compose exec app python seed.py
```

Visit: http://localhost:8000/docs

---

## 🔑 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | postgresql+asyncpg://... | Async PostgreSQL URL |
| `SYNC_DATABASE_URL` | postgresql://... | Sync URL (for Alembic) |
| `REDIS_URL` | redis://localhost:6379 | Redis URL |
| `SECRET_KEY` | (required) | JWT signing secret (32+ chars) |
| `ALGORITHM` | HS256 | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Token expiry |
| `DEBUG` | True | SQLAlchemy echo |

---

## 📡 API Documentation

Full interactive docs at: **http://localhost:8000/docs**

### Authentication

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Register new user | None |
| POST | `/api/v1/auth/login` | Login → JWT token | None |
| GET | `/api/v1/users/me` | Current user profile | User |

### Auctions

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/auctions/` | Create auction | User |
| GET | `/api/v1/auctions/` | List / search auctions | None |
| GET | `/api/v1/auctions/{id}` | Get auction detail | None |
| PUT | `/api/v1/auctions/{id}` | Update auction | Owner/Admin |
| DELETE | `/api/v1/auctions/{id}` | Cancel auction | Owner/Admin |
| POST | `/api/v1/auctions/{id}/suspend` | Suspend auction | Admin |
| POST | `/api/v1/auctions/{id}/complete` | Complete auction | Admin |

#### Filter Parameters for GET /auctions/
```
?title=laptop&category=electronics&status=active&min_price=100&max_price=1000&skip=0&limit=20
```

### Bids

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/bids/` | Place a bid (REST) | User |
| GET | `/api/v1/bids/{auction_id}` | Bid history for auction | None |
| GET | `/api/v1/bids/me/history` | My bid history | User |
| GET | `/api/v1/bids/me/won` | My won auctions | User |
| POST | `/api/v1/bids/auto` | Set auto-bid | User |

### Analytics (Admin only)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/analytics/` | Full analytics dashboard |

---

## 🔌 WebSocket Guide

### Connection

```
ws://localhost:8000/ws/auction/{auction_id}?token=<JWT>
```

> Token is optional for viewing. Required to place bids.

### Messages you can SEND

```json
// Place a bid
{"type": "place_bid", "amount": 250.00}

// Heartbeat
{"type": "ping"}
```

### Messages you RECEIVE

```json
// On connect: current state
{"type": "auction_state", "current_price": 100.0, "status": "active", "end_time": "...", "viewers": 5}

// New bid placed
{"type": "new_bid", "bidder": "alice", "amount": 250.0, "timestamp": "...", "is_auto": false}

// Auto-bid triggered
{"type": "new_bid", "bidder": "bob", "amount": 251.0, "is_auto": true}

// You were outbid
{"type": "outbid", "message": "You were outbid! New price: 251.0", "new_amount": 251.0}

// Auction ending in < 5 minutes
{"type": "auction_ending_soon", "end_time": "..."}

// Auction completed
{"type": "auction_ended", "winner_id": "...", "winning_bid": 251.0}

// You won!
{"type": "auction_won", "winning_bid": 251.0, "message": "Congratulations!"}

// Error
{"type": "error", "message": "Bid must be higher than current price: 250.0"}
```

### WebSocket Flow Diagram

```
Client A                    Server                     Client B
   |                           |                           |
   |-- ws connect + token ---->|                           |
   |<-- auction_state ---------|                           |
   |                           |<-- ws connect + token ----|
   |                           |---- auction_state ------->|
   |                           |                           |
   |-- place_bid: 150 -------->|                           |
   |                           |-- validate bid            |
   |                           |-- save to DB              |
   |                           |-- check auto-bids         |
   |<-- new_bid: 150 ----------|-------------------------->|
   |                           |                           |
   |                           |  (auto-bid triggers)      |
   |<-- outbid notification ---|                           |
   |<-- new_bid: 151 (auto) ---|-------------------------->|
   |                           |                           |
   |  (auction timer expires)  |                           |
   |                           |-- APScheduler job runs    |
   |                           |-- complete_auction()      |
   |<-- auction_ended: B wins -|-------------------------->|
   |                           |---- auction_won: B ------>|
```

---

## 🧪 Running Tests

```bash
# Install test dependencies (included in requirements.txt)
pip install aiosqlite

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_auth.py -v
pytest tests/test_bids.py -v
```

Tests use **SQLite in-memory** — no PostgreSQL needed for testing.

---

## 🗄️ Database Schema

```
users
├── id (UUID PK)
├── username (unique)
├── email (unique)
├── hashed_password
├── full_name
├── role (admin | user)
├── is_active
├── is_suspended
├── created_at
└── updated_at

auctions
├── id (UUID PK)
├── title
├── description
├── starting_price
├── current_price        ← updated on every bid
├── start_time
├── end_time
├── category (enum)
├── status (draft | active | completed | cancelled | suspended)
├── creator_id (FK → users)
├── created_at
└── updated_at

bids
├── id (UUID PK)
├── auction_id (FK → auctions)
├── bidder_id (FK → users)
├── amount
├── is_auto              ← true if placed by auto-bid system
├── timestamp
├── created_at
└── updated_at

auction_winners
├── id (UUID PK)
├── auction_id (FK → auctions, unique)
├── winner_id (FK → users)
├── winning_bid
├── completion_time
├── created_at
└── updated_at

auto_bids
├── id (UUID PK)
├── auction_id (FK → auctions)
├── user_id (FK → users)
├── max_amount
├── is_active
├── created_at
└── updated_at
```

---

## 🔐 Default Credentials (after seeding)

| Role | Username | Password |
|---|---|---|
| Admin | admin | admin123 |
| User | alice | alice123 |
| User | bob | bob123 |

---

## 📦 Background Jobs (APScheduler)

| Job | Interval | Description |
|---|---|---|
| `activate_auctions` | 30s | Activates draft auctions past start_time |
| `complete_auctions` | 30s | Completes active auctions past end_time |
| `ending_soon_auctions` | 60s | Broadcasts warning for auctions ending in < 5min |
