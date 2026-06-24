# 🚀 Step-by-Step Setup Guide (VSCode)

## Prerequisites — Install These First

| Tool | Download |
|---|---|
| Python 3.11+ | https://python.org/downloads |
| PostgreSQL 16 | https://postgresql.org/download |
| Redis | https://redis.io/download OR use Docker |
| Docker Desktop | https://docker.com/products/docker-desktop (optional) |
| VSCode | https://code.visualstudio.com |
| VSCode Python extension | Search "Python" by Microsoft in Extensions |

---

## Option A — Run with Docker (Easiest, Recommended)

### Step 1: Open the project in VSCode
```bash
# Open terminal in VSCode (Ctrl+` )
cd auction-platform
```

### Step 2: Start all services
```bash
docker compose up --build
```
This starts PostgreSQL, Redis, and the FastAPI app together.

### Step 3: Seed sample data
Open a **new terminal** in VSCode:
```bash
docker compose exec app python seed.py
```

### Step 4: Open the API docs
Navigate to: **http://localhost:8000/docs**

Done! ✅

---

## Option B — Run Locally (Manual Setup)

### Step 1: Create virtual environment
```bash
# In VSCode terminal (Ctrl+`)
cd auction-platform
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### Step 2: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Set up PostgreSQL

Open pgAdmin or psql and run:
```sql
CREATE USER auction_user WITH PASSWORD 'auction_pass';
CREATE DATABASE auction_db OWNER auction_user;
```

Or in terminal:
```bash
psql -U postgres -c "CREATE USER auction_user WITH PASSWORD 'auction_pass';"
psql -U postgres -c "CREATE DATABASE auction_db OWNER auction_user;"
```

### Step 4: Set up Redis

**Option 1 — Docker (easiest):**
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

**Option 2 — Install locally:**
- Windows: https://github.com/microsoftarchive/redis/releases
- Mac: `brew install redis && brew services start redis`
- Linux: `sudo apt install redis-server && sudo systemctl start redis`

### Step 5: Configure environment
```bash
cp .env.example .env
```
Edit `.env` if your PostgreSQL credentials differ. The defaults match what we created above.

### Step 6: Seed the database
```bash
python seed.py
```
You should see:
```
✅ Seed complete!
Admin: admin / admin123
User 1: alice / alice123
User 2: bob / bob123
```

### Step 7: Run the server
```bash
uvicorn app.main:app --reload --port 8000
```

Or press **F5** in VSCode (uses the `.vscode/launch.json` config).

---

## 🧪 Running Tests

Tests use **SQLite in-memory** — no PostgreSQL needed:

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run a specific test file
pytest tests/test_auth.py -v
pytest tests/test_bids.py -v

# Run with coverage report
pytest --cov=app --cov-report=html
# Then open: htmlcov/index.html
```

---

## 🌐 Using the API

### 1. Open Swagger UI
→ http://localhost:8000/docs

### 2. Register & Login

Click **POST /api/v1/auth/register** → Try it out:
```json
{
  "username": "myuser",
  "email": "me@example.com",
  "full_name": "My Name",
  "password": "mypassword"
}
```

Click **POST /api/v1/auth/login**:
```json
{
  "username": "admin",
  "password": "admin123"
}
```
Copy the `access_token` from the response.

### 3. Authorize in Swagger
Click the 🔒 **Authorize** button (top right) → paste your token → Authorize.

### 4. Create an Auction
Click **POST /api/v1/auctions/** → Try it out:
```json
{
  "title": "My Laptop",
  "description": "Great condition",
  "starting_price": "500.00",
  "start_time": "2026-06-16T10:00:00Z",
  "end_time": "2026-06-17T10:00:00Z",
  "category": "electronics"
}
```

### 5. Import Postman Collection
1. Open Postman
2. Click **Import** → select `postman_collection.json`
3. Set variable `base_url` = `http://localhost:8000/api/v1`
4. Run **Login** first — it auto-saves the token

---

## 🔌 Testing WebSockets

### Using the browser console:
```javascript
// Connect (replace TOKEN and AUCTION_ID)
const ws = new WebSocket("ws://localhost:8000/ws/auction/AUCTION_ID?token=TOKEN");

ws.onmessage = (e) => console.log("Received:", JSON.parse(e.data));
ws.onopen = () => console.log("Connected!");

// Place a bid
ws.send(JSON.stringify({ type: "place_bid", amount: 600 }));

// Ping
ws.send(JSON.stringify({ type: "ping" }));
```

### Using websocat (CLI tool):
```bash
# Install: https://github.com/vi/websocat
websocat "ws://localhost:8000/ws/auction/AUCTION_ID?token=TOKEN"
```

---

## ✅ Checklist

- [ ] PostgreSQL running and `auction_db` created
- [ ] Redis running on port 6379
- [ ] `.env` file configured
- [ ] `pip install -r requirements.txt` completed
- [ ] `python seed.py` ran successfully
- [ ] `uvicorn app.main:app --reload` running
- [ ] http://localhost:8000/docs opens
- [ ] Login works with `admin` / `admin123`
- [ ] Tests pass with `pytest`

---

## 🐛 Common Issues

| Problem | Fix |
|---|---|
| `asyncpg connection refused` | PostgreSQL not running. Start it or use Docker |
| `redis.exceptions.ConnectionError` | Redis not running. App works without Redis but logs a warning |
| `ModuleNotFoundError` | Virtual env not activated. Run `source venv/bin/activate` |
| Port 8000 already in use | Change port: `uvicorn app.main:app --port 8001` |
| Tests fail with import error | Run `pip install aiosqlite` |
