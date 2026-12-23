import pytest
from db import SQLModel
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from mistralai.workflows.testing.fixtures import (  # noqa: F401
    clear_dependency_cache,
    event_loop,
    mock_upsert_search_attributes,
    setup_test_config,
    temporal_env,
)
from worker.workflows import google_drive, reminders


@pytest.fixture
async def session_maker(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'worker.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(google_drive, "get_session_maker", lambda: sessions)
    monkeypatch.setattr(reminders, "get_session_maker", lambda: sessions)
    yield sessions
    await engine.dispose()
