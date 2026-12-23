from collections.abc import AsyncGenerator

import pytest
from api.routers.api.muscu.route import get_db
from db import SQLModel
from env.telemetry import env as telemetry_env
from fastapi.testclient import TestClient
from mistralai_capabilities.fastapi.hooks import FastAPIHooks
from mistralai_capabilities.fastapi.routing import create_api_router
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from utils.mistral import install_caller_credentials

telemetry_env.telemetry_enabled = False


@pytest.fixture
def client(tmp_path):
    from api.main import create_app

    install_caller_credentials(None)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")

    async def create_tables() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)

    import asyncio

    asyncio.run(create_tables())
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db() -> AsyncGenerator:
        async with sessions() as session:
            yield session

    app = create_app(
        hooks=FastAPIHooks.empty(),
        router=create_api_router("api.routers"),
    )
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    asyncio.run(engine.dispose())
