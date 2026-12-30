import os

import pytest

# The application intentionally has no hard-coded secret fallbacks.  Tests set
# deterministic, test-only values before importing app.main.
os.environ.setdefault("SECRET_KEY", "pytest-only-signing-key-0123456789abcdef")
os.environ.setdefault("ADMIN_KEY", "pytest-only-admin-key-0123456789abcdef")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_bootstrap.db")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def get_test_db():
    """Return a new test database session. Caller must close it."""
    return TestingSessionLocal()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)
