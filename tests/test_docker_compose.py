"""Docker Compose must not ship shared passwords or expose services to the network."""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
COMPOSE_TEXT = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
COMPOSE = yaml.safe_load(COMPOSE_TEXT)
SERVICES = COMPOSE["services"]


def test_no_well_known_default_credentials():
    for default in ("minioadmin", "securepassword"):
        assert default not in COMPOSE_TEXT


def test_passwords_are_required_from_env():
    db_env = SERVICES["db"]["environment"]
    assert db_env["POSTGRES_PASSWORD"].startswith("${POSTGRES_PASSWORD:?")
    minio_env = SERVICES["minio"]["environment"]
    assert minio_env["MINIO_ROOT_USER"].startswith("${MINIO_ROOT_USER:?")
    assert minio_env["MINIO_ROOT_PASSWORD"].startswith("${MINIO_ROOT_PASSWORD:?")


def test_published_ports_are_localhost_only():
    for name, service in SERVICES.items():
        for port in service.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"{name} publishes {port} on all interfaces"


def test_database_is_not_published():
    assert "ports" not in SERVICES["db"]
