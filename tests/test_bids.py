import pytest
import uuid
from tests.conftest import get_auth_headers
from app.models.user import User, UserRole
from app.core.security import get_password_hash
from decimal import Decimal


@pytest.mark.asyncio
async def test_place_bid(client, db, test_user, test_auction):
    # Create a second user to bid (can't bid on own auction)
    bidder = User(
        id=uuid.uuid4(),
        username="bidder1",
        email="bidder1@example.com",
        hashed_password=get_password_hash("pass123"),
        role=UserRole.user,
        is_active=True,
        is_suspended=False,
    )
    db.add(bidder)
    await db.commit()
    await db.refresh(bidder)

    headers = get_auth_headers(bidder)
    response = await client.post("/api/v1/bids/", json={
        "auction_id": str(test_auction.id),
        "amount": "150.00",
    }, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert float(data["amount"]) == 150.0
    assert data["bidder_id"] == str(bidder.id)


@pytest.mark.asyncio
async def test_bid_lower_than_current(client, db, test_user, test_auction):
    bidder = User(
        id=uuid.uuid4(),
        username="bidder2",
        email="bidder2@example.com",
        hashed_password=get_password_hash("pass123"),
        role=UserRole.user,
        is_active=True,
        is_suspended=False,
    )
    db.add(bidder)
    await db.commit()

    headers = get_auth_headers(bidder)
    response = await client.post("/api/v1/bids/", json={
        "auction_id": str(test_auction.id),
        "amount": "50.00",  # Lower than starting price of 100
    }, headers=headers)
    assert response.status_code == 400
    assert "higher than current price" in response.json()["detail"]


@pytest.mark.asyncio
async def test_bid_on_own_auction(client, test_user, test_auction):
    headers = get_auth_headers(test_user)
    response = await client.post("/api/v1/bids/", json={
        "auction_id": str(test_auction.id),
        "amount": "200.00",
    }, headers=headers)
    assert response.status_code == 400
    assert "own auction" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_auction_bids(client, db, test_user, test_auction):
    bidder = User(
        id=uuid.uuid4(),
        username="bidder3",
        email="bidder3@example.com",
        hashed_password=get_password_hash("pass123"),
        role=UserRole.user,
        is_active=True,
        is_suspended=False,
    )
    db.add(bidder)
    await db.commit()

    headers = get_auth_headers(bidder)
    await client.post("/api/v1/bids/", json={
        "auction_id": str(test_auction.id),
        "amount": "120.00",
    }, headers=headers)

    response = await client.get(f"/api/v1/bids/{test_auction.id}")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_bid_history(client, db, test_user, test_auction):
    bidder = User(
        id=uuid.uuid4(),
        username="bidder4",
        email="bidder4@example.com",
        hashed_password=get_password_hash("pass123"),
        role=UserRole.user,
        is_active=True,
        is_suspended=False,
    )
    db.add(bidder)
    await db.commit()

    headers = get_auth_headers(bidder)
    await client.post("/api/v1/bids/", json={
        "auction_id": str(test_auction.id),
        "amount": "130.00",
    }, headers=headers)

    response = await client.get("/api/v1/bids/me/history", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_set_auto_bid(client, db, test_user, test_auction):
    bidder = User(
        id=uuid.uuid4(),
        username="autobidder",
        email="auto@example.com",
        hashed_password=get_password_hash("pass123"),
        role=UserRole.user,
        is_active=True,
        is_suspended=False,
    )
    db.add(bidder)
    await db.commit()

    headers = get_auth_headers(bidder)
    response = await client.post("/api/v1/bids/auto", json={
        "auction_id": str(test_auction.id),
        "max_amount": "500.00",
    }, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert float(data["max_amount"]) == 500.0
    assert data["is_active"] is True
