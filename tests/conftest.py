import os

# Settings now require these secrets; give the test run throwaway values
# before the app is imported.
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-not-for-production-0123456789")
os.environ.setdefault("ADMIN_PASSWORD", "test-only-admin-password")
os.environ.setdefault("S3_ACCESS_KEY", "test-only-s3-user")
os.environ.setdefault("S3_SECRET_KEY", "test-only-s3-secret")

import pytest

from src.backend.limiter import limiter


@pytest.fixture(autouse=True)
def reset_rate_limits():
    # Every test talks to the app from the same client address, so without a
    # reset one test's requests count against the next test's limit.
    limiter.reset()
    yield
