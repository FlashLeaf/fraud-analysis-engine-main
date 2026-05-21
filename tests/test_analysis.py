import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch
import os

from src.backend.main import app
from src.backend.database import engine, Base
import pytest_asyncio
from botocore.exceptions import ClientError

@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def auth_tokens():
    # Register and login to get tokens for two users
    tokens = {}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        for user in ["user1", "user2"]:
            await ac.post("/api/auth/register", json={
                "username": user,
                "email": f"{user}@example.com",
                "password": "password123",
                "role": "investigator"
            })
            response = await ac.post("/api/auth/login", data={
                "username": user,
                "password": "password123"
            })
            tokens[user] = response.json()["access_token"]
    return tokens

@pytest.mark.asyncio
async def test_unauthorized_analysis_returns_401():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post("/api/analysis/process", files={"file": ("test.csv", b"dummy")})
        assert response.status_code == 401

@pytest.mark.asyncio
@patch("src.backend.routers.analysis_router.process_fraud_analysis")
@patch("src.backend.routers.analysis_router.upload_artifact")
@patch("src.backend.routers.analysis_router.generate_presigned_url")
async def test_process_analysis_returns_urls(mock_gen_url, mock_upload, mock_process, auth_tokens):
    # Setup mocks
    mock_process.return_value = {
        "total_traced": 100, "total_disputed": 50, "suspect_count": 1, "cashout_count": 1,
        "narrative": "Test narrative", "sheet_log": [], "integrated_leads": [], 
        "suspect_accounts": [], "cashout_accounts": [], 
        "flow_network_html_path": "dummy.html", "word_report_docx_path": "dummy.docx",
        "cashout_csv_path": "dummy.csv", "suspects_csv_path": "dummy_suspect.csv"
    }
    # Create dummy files to avoid os.path.exists failing
    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        with open(p, "w") as f: f.write("test")
        
    mock_gen_url.return_value = "https://s3.amazonaws.com/test-url"
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        headers = {"Authorization": f"Bearer {auth_tokens['user1']}"}
        files = {"file": ("test.csv", b"dummy data")}
        response = await ac.post("/api/analysis/process", headers=headers, files=files)
        
    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        if os.path.exists(p): os.remove(p)
        
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert "word_report_base64" not in data # Ensure Base64 is removed
    assert data["word_report_docx_url"] == "https://s3.amazonaws.com/test-url"

@pytest.mark.asyncio
@patch("src.backend.routers.analysis_router.process_fraud_analysis")
@patch("src.backend.routers.analysis_router.upload_artifact")
async def test_process_analysis_s3_unavailable(mock_upload, mock_process, auth_tokens):
    mock_process.return_value = {
        "total_traced": 0, "total_disputed": 0, "suspect_count": 0, "cashout_count": 0,
        "narrative": "", "sheet_log": [], "integrated_leads": [], 
        "suspect_accounts": [], "cashout_accounts": [], 
        "flow_network_html_path": "dummy.html", "word_report_docx_path": "dummy.docx",
        "cashout_csv_path": "dummy.csv", "suspects_csv_path": "dummy_suspect.csv"
    }
    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        with open(p, "w") as f: f.write("test")
        
    # Simulate connection error
    mock_upload.side_effect = ConnectionError("Connection refused")
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        headers = {"Authorization": f"Bearer {auth_tokens['user1']}"}
        files = {"file": ("test.csv", b"dummy data")}
        response = await ac.post("/api/analysis/process", headers=headers, files=files)
        
    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        if os.path.exists(p): os.remove(p)
        
    assert response.status_code == 503
    assert "unavailable" in response.json()["detail"].lower()

@pytest.mark.asyncio
@patch("src.backend.routers.analysis_router.process_fraud_analysis")
@patch("src.backend.routers.analysis_router.upload_artifact")
@patch("src.backend.routers.analysis_router.generate_presigned_url")
async def test_refresh_urls_ownership_and_404(mock_gen_url, mock_upload, mock_process, auth_tokens):
    mock_process.return_value = {
        "total_traced": 0, "total_disputed": 0, "suspect_count": 0, "cashout_count": 0,
        "narrative": "", "sheet_log": [], "integrated_leads": [], 
        "suspect_accounts": [], "cashout_accounts": [], 
        "flow_network_html_path": "dummy.html", "word_report_docx_path": "dummy.docx",
        "cashout_csv_path": "dummy.csv", "suspects_csv_path": "dummy_suspect.csv"
    }
    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        with open(p, "w") as f: f.write("test")
    mock_gen_url.return_value = "https://s3.amazonaws.com/test-url"
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        headers_u1 = {"Authorization": f"Bearer {auth_tokens['user1']}"}
        headers_u2 = {"Authorization": f"Bearer {auth_tokens['user2']}"}
        
        # User 1 creates job
        files = {"file": ("test.csv", b"dummy data")}
        res = await ac.post("/api/analysis/process", headers=headers_u1, files=files)
        assert res.status_code == 200
        job_id = res.json()["job_id"]
        
        # User 2 tries to refresh URLs for User 1's job
        res_403 = await ac.get(f"/api/analysis/{job_id}/refresh-urls", headers=headers_u2)
        assert res_403.status_code == 403
        
        # User 1 refreshes their own job
        res_200 = await ac.get(f"/api/analysis/{job_id}/refresh-urls", headers=headers_u1)
        assert res_200.status_code == 200
        assert res_200.json()["job_id"] == job_id
        assert res_200.json()["word_report_docx_url"] == "https://s3.amazonaws.com/test-url"
        
        # Refresh non-existent job
        res_404 = await ac.get("/api/analysis/nonexistent-uuid/refresh-urls", headers=headers_u1)
        assert res_404.status_code == 404

    for p in ["dummy.html", "dummy.docx", "dummy.csv", "dummy_suspect.csv"]:
        if os.path.exists(p): os.remove(p)
