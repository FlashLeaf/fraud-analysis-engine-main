import pytest
from httpx import AsyncClient, ASGITransport
from src.backend.main import app
from src.backend.database import engine, Base

import pytest_asyncio

@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.mark.asyncio
async def test_invalid_email_format_rejected():
    """Test that input validation blocks invalid email formats."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/auth/register", json={
            "username": "testuser",
            "email": "not-an-email",
            "password": "securepassword",
            "role": "investigator"
        })
    assert response.status_code == 422
    assert "value is not a valid email address" in response.text

@pytest.mark.asyncio
async def test_missing_fields_rejected():
    """Test that input validation blocks missing required fields."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/auth/register", json={
            "username": "testuser",
        })
    assert response.status_code == 422
    assert "Field required" in response.text or "field required" in response.text.lower()

@pytest.mark.asyncio
async def test_login_success_returns_jwt():
    """Test that valid credentials return a signed JWT."""
    # First, register a user
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        await ac.post("/api/auth/register", json={
            "username": "jwtuser",
            "email": "jwtuser@example.com",
            "password": "password123",
            "role": "investigator"
        })
        
        # Then login
        response = await ac.post("/api/auth/login", data={
            "username": "jwtuser",
            "password": "password123"
        })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_login_failure_returns_401():
    """Test that invalid credentials fail safely without exposing user existence."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/auth/login", data={
            "username": "nonexistent",
            "password": "wrongpassword"
        })
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password"

@pytest.mark.asyncio
async def test_investigator_cannot_access_audit_logs():
    """Test RBAC: investigator role gets 403 when accessing admin endpoints."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Register investigator
        await ac.post("/api/auth/register", json={
            "username": "invuser",
            "email": "invuser@example.com",
            "password": "password123",
            "role": "investigator"
        })
        
        # Login
        login_res = await ac.post("/api/auth/login", data={
            "username": "invuser",
            "password": "password123"
        })
        token = login_res.json()["access_token"]
        
        # Try to access audit logs
        response = await ac.post("/api/audit-logs", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
    assert response.json()["detail"] == "Not enough permissions"

@pytest.mark.asyncio
async def test_login_rate_limit_exceeded():
    """Test Rate Limiting: sending too many login requests gets 429."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Send 6 requests in rapid succession
        for _ in range(5):
            await ac.post("/api/auth/login", data={
                "username": "rateuser",
                "password": "password"
            })
        
        # The 6th request should be rate limited
        response = await ac.post("/api/auth/login", data={
            "username": "rateuser",
            "password": "password"
        })
        
    assert response.status_code == 429
    assert "Rate limit exceeded" in response.text

@pytest.mark.asyncio
async def test_health_ready_endpoints():
    """Test that /health and /ready endpoints are unauthenticated and return correctly."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        health_resp = await ac.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json() == {"status": "ok"}
        
        ready_resp = await ac.get("/ready")
        assert ready_resp.status_code == 200
        assert ready_resp.json() == {"status": "ready", "database": "connected"}

@pytest.mark.asyncio
async def test_logging_does_not_contain_request_body(caplog):
    """Test that error events do NOT contain the raw request body."""
    import logging
    caplog.set_level(logging.INFO, logger="fraud_backend")
    
    sensitive_password = "SUPER_SECRET_PASSWORD_123"
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/auth/login", data={
            "username": "nonexistent",
            "password": sensitive_password
        })
        
    assert response.status_code == 401
    
    # Verify the sensitive password is not in any of the log messages
    for record in caplog.records:
        assert sensitive_password not in record.message
        
        # If extra_info dict was passed
        if hasattr(record, "extra_info"):
            assert sensitive_password not in str(record.extra_info)

@pytest.mark.asyncio
async def test_repeated_unauthorized_logging_correlation(caplog):
    """Simulate repeated unauthorized access and assert log entries correlate by request_id/user_id."""
    import logging
    caplog.set_level(logging.INFO, logger="fraud_backend")
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Request 1
        resp1 = await ac.post("/api/audit-logs")
        assert resp1.status_code == 401
        
        # Request 2
        resp2 = await ac.post("/api/audit-logs")
        assert resp2.status_code == 401
        
    # Analyze logs
    request_records = [r for r in caplog.records if r.message == "Request Completed"]
    # We should have at least 2 completed requests with 401 status
    unauth_records = [r for r in request_records if hasattr(r, "extra_info") and r.extra_info.get("status_code") == 401]
    
    assert len(unauth_records) >= 2
    
    for record in unauth_records:
        assert "request_id" in record.extra_info
        assert record.extra_info["event_type"] == "auth_failure"
        assert record.extra_info["user_id"] == "anonymous"  # No valid token provided

@pytest.mark.asyncio
async def test_register_cannot_choose_admin_role():
    """Self-registration must not grant admin, whatever role the client sends."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/auth/register", json={
            "username": "sneaky",
            "email": "sneaky@example.com",
            "password": "password123",
            "role": "admin"
        })
        assert response.status_code == 201
        assert response.json()["role"] == "investigator"

        login_res = await ac.post("/api/auth/login", data={
            "username": "sneaky",
            "password": "password123"
        })
        token = login_res.json()["access_token"]
        audit = await ac.post("/api/audit-logs", headers={"Authorization": f"Bearer {token}"})
    assert audit.status_code == 403

@pytest.mark.asyncio
async def test_forged_token_name_not_logged(caplog):
    """A token signed with the wrong key is rejected and its username never reaches the log."""
    import logging
    import jwt
    caplog.set_level(logging.INFO, logger="fraud_backend")

    forged = jwt.encode({"sub": "admin", "role": "admin"}, "attacker-chosen-key-that-is-not-the-server-secret-0123", algorithm="HS256")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/audit-logs", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401

    records = [r for r in caplog.records if hasattr(r, "extra_info") and r.extra_info.get("url") == "/api/audit-logs"]
    assert records
    for record in records:
        assert record.extra_info["user_id"] == "invalid_token"

def test_settings_require_secrets(monkeypatch):
    """The app refuses to start without a JWT secret and admin password."""
    from pydantic import ValidationError
    from src.backend.config import Settings
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

def test_settings_require_s3_credentials(monkeypatch):
    """No fallback to MinIO's well-known minioadmin credentials."""
    from pydantic import ValidationError
    from src.backend.config import Settings
    monkeypatch.delenv("S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("S3_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

@pytest.mark.asyncio
async def test_valid_token_username_is_logged(caplog):
    """A correctly signed token puts the real username in the audit log."""
    import logging
    caplog.set_level(logging.INFO, logger="fraud_backend")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        await ac.post("/api/auth/register", json={
            "username": "loggeduser",
            "email": "loggeduser@example.com",
            "password": "password123"
        })
        login_res = await ac.post("/api/auth/login", data={
            "username": "loggeduser",
            "password": "password123"
        })
        token = login_res.json()["access_token"]
        await ac.post("/api/audit-logs", headers={"Authorization": f"Bearer {token}"})

    records = [r for r in caplog.records if hasattr(r, "extra_info") and r.extra_info.get("url") == "/api/audit-logs"]
    assert records
    assert all(r.extra_info["user_id"] == "loggeduser" for r in records)
