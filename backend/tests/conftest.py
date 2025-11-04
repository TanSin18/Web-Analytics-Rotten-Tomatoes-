"""
Pytest configuration and fixtures
"""
import pytest
import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import Base
from app.core.config import settings


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session"""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
def sample_movie_data():
    """Sample movie data for testing"""
    return {
        "rt_id": "test_movie",
        "title": "Test Movie",
        "year": 2024,
        "rating": "PG-13",
        "tomatometer_score": 85,
        "audience_score": 90,
        "synopsis": "A test movie for testing purposes",
        "genres": {"genres": ["Action", "Drama"]},
        "director": "Test Director",
    }


@pytest.fixture
def sample_review_data():
    """Sample review data for testing"""
    return {
        "author": "Test Critic",
        "content": "This is a great movie!",
        "rating": 4.5,
        "review_type": "critic",
        "publication": "Test Publication",
    }
