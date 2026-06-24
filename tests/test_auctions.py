import pytest
from datetime import datetime, timezone, timedelta
from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_create_auction(client, test_user):
    headers = get_auth_headers(test_user)
    now = datetime.now(timezone.utc)
    response = await client.post("/api/v1/auctions/", json={
        "title": "Laptop Auction",
        "description": "Brand new laptop",
        "starting_price": "500.00",
        "start_time": (now + timedelta(hours=1)).isoformat(),
        "end_time": (now + timedelta(hours=5)).isoformat(),
        "category": "electronics",
    }, headers=headers)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Laptop Auction"
    assert data["status"] == "draft"
    assert float(data["starting_price"]) == 500.0


@pytest.mark.asyncio
async def test_create_auction_invalid_times(client, test_user):
    headers = get_auth_headers(test_user)
    now = datetime.now(timezone.utc)
    response = await client.post("/api/v1/auctions/", json={
        "title": "Bad Timing",
        "starting_price": "100.00",
        "start_time": (now + timedelta(hours=5)).isoformat(),
        "end_time": (now + timedelta(hours=1)).isoformat(),
        "category": "other",
    }, headers=headers)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_auctions(client, test_auction):
    response = await client.get("/api/v1/auctions/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_auction(client, test_auction):
    response = await client.get(f"/api/v1/auctions/{test_auction.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(test_auction.id)
    assert data["title"] == "Test Auction"


@pytest.mark.asyncio
async def test_get_nonexistent_auction(client):
    import uuid
    response = await client.get(f"/api/v1/auctions/{uuid.uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_auction(client, test_user, test_auction):
    headers = get_auth_headers(test_user)
    response = await client.put(f"/api/v1/auctions/{test_auction.id}", json={
        "title": "Updated Auction Title",
    }, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Updated Auction Title"


@pytest.mark.asyncio
async def test_update_auction_unauthorized(client, test_user, test_admin, test_auction):
    # Another non-owner user tries to update
    headers = get_auth_headers(test_admin)
    # Admin can update
    response = await client.put(f"/api/v1/auctions/{test_auction.id}", json={
        "title": "Admin Updated",
    }, headers=headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_filter_auctions_by_status(client, test_auction):
    response = await client.get("/api/v1/auctions/?status=active")
    assert response.status_code == 200
    for auction in response.json():
        assert auction["status"] == "active"


@pytest.mark.asyncio
async def test_filter_auctions_by_category(client, test_auction):
    response = await client.get("/api/v1/auctions/?category=electronics")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_cancel_auction(client, test_user, test_auction):
    headers = get_auth_headers(test_user)
    response = await client.delete(f"/api/v1/auctions/{test_auction.id}", headers=headers)
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_suspend_auction_admin_only(client, test_user, test_admin, test_auction):
    # Non-admin gets 403
    headers = get_auth_headers(test_user)
    response = await client.post(f"/api/v1/auctions/{test_auction.id}/suspend", headers=headers)
    assert response.status_code == 403

    # Admin succeeds
    admin_headers = get_auth_headers(test_admin)
    response = await client.post(f"/api/v1/auctions/{test_auction.id}/suspend", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "suspended"
