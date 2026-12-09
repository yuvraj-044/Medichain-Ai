"""End-to-end smoke tests for MediChain AI API endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_and_authenticated_endpoints():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] in ("healthy", "degraded")

        login = await client.post(
            "/api/v1/auth/login",
            json={"email": "superadmin@medichain.ai", "password": "superadmin123"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        endpoints = [
            "/api/v1/auth/me",
            "/api/v1/hospitals",
            "/api/v1/medicines",
            "/api/v1/medicines/categories",
            "/api/v1/inventory",
            "/api/v1/inventory/batches",
            "/api/v1/inventory/summary",
            "/api/v1/forecasting/network-summary",
            "/api/v1/forecasting/critical-shortages",
            "/api/v1/expiry/statistics",
            "/api/v1/expiry/batches/expiring",
            "/api/v1/transfers/",
            "/api/v1/transfers/recommendations",
            "/api/v1/procurement/statistics",
            "/api/v1/procurement/recommendations",
            "/api/v1/procurement/orders",
            "/api/v1/procurement/suppliers",
            "/api/v1/simulations/presets",
            "/api/v1/network-map/hospitals",
            "/api/v1/network-map/transfers",
            "/api/v1/network-map/distance-matrix",
            "/api/v1/analytics/dashboard",
            "/api/v1/analytics/network-overview",
            "/api/v1/analytics/consumption",
            "/api/v1/analytics/inventory",
            "/api/v1/analytics/financial",
            "/api/v1/ai/assistant/status",
            "/api/v1/ai/assistant/suggestions",
            "/api/v1/notifications",
        ]

        for ep in endpoints:
            resp = await client.get(ep, headers=headers)
            assert resp.status_code == 200, f"{ep} returned {resp.status_code}: {resp.text}"

        ask_resp = await client.post(
            "/api/v1/ai/assistant/ask",
            json={"question": "What are the current critical shortage risks?"},
            headers=headers,
        )
        assert ask_resp.status_code == 200
        assert "answer" in ask_resp.json()
