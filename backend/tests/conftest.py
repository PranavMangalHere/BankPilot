import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Base


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Rate-limit state is process-wide; every test starts with a clean slate."""
    from app.utils.rate_limit import limiter

    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def fixed_now():
    """A fixed clock for functions that accept `now` (OTP, notification worker)."""
    from datetime import UTC, datetime

    return datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)


@pytest.fixture
def sms_sender():
    """In-memory SMS sender: inspect `.sent` instead of sending anything."""
    from app.utils.notifications import LoggingSmsSender

    return LoggingSmsSender()


@pytest.fixture
def db():
    """Fresh in-memory database per test (shared across threads)."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db):
    """API client whose get_db dependency uses the test database."""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(client):
    """Sign up a user and return (auth headers, user_id)."""
    counter = iter(range(1, 1000))

    def _make():
        n = next(counter)
        creds = {
            "email": f"user{n}@example.com",
            "phone": f"+9198765{n:05d}",
            "password": "Secret123",
        }
        user_id = client.post("/api/auth/signup", json=creds).json()["user_id"]
        token = client.post(
            "/api/auth/login", json={"email": creds["email"], "password": creds["password"]}
        ).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}, user_id

    return _make


@pytest.fixture
def storage(tmp_path):
    """Photo storage rooted in a temp dir with a tiny size limit."""
    from app.dependencies import get_photo_storage
    from app.utils.file_storage import PhotoStorage

    instance = PhotoStorage(tmp_path, max_bytes=1024)
    app.dependency_overrides[get_photo_storage] = lambda: instance
    return instance
