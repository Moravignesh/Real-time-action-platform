import pytest
from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_analytics_admin_only(client, test_user, test_admin):
    # Regular user should be denied
    user_headers = get_auth_headers(test_user)
    response = await client.get("/api/v1/analytics/", headers=user_headers)
    assert response.status_code == 403

    # Admin should succeed
    admin_headers = get_auth_headers(test_admin)
    response = await client.get("/api/v1/analytics/", headers=admin_headers)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_analytics_structure(client, test_admin, test_auction):
    headers = get_auth_headers(test_admin)
    response = await client.get("/api/v1/analytics/", headers=headers)
    assert response.status_code == 200
    data = response.json()

    required_keys = [
        "total_auctions", "active_auctions", "completed_auctions",
        "cancelled_auctions", "total_bids", "top_bidders", "popular_categories"
    ]
    for key in required_keys:
        assert key in data, f"Missing key: {key}"

    assert isinstance(data["total_auctions"], int)
    assert isinstance(data["active_auctions"], int)
    assert isinstance(data["top_bidders"], list)
    assert isinstance(data["popular_categories"], list)
