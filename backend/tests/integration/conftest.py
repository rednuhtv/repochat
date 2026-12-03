import pytest

from app.main import app


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """slowapi's in-memory storage is process-global and keys on client IP, which TestClient
    shares across every test in this process — without a reset, rate-limit state leaks between
    unrelated tests."""
    app.state.limiter.reset()
    yield
