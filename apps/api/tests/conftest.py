from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lookout.api.app import create_app
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect, migrate
from tests.support import FakeExtractor, ingest_dataset


@pytest.fixture
def config(tmp_path: Path) -> Config:
    base = load_config()
    test_config = Config(tmp_path / "test.db", base.migrations_dir, "source", "", base.llm_base_url, base.llm_model)
    migrate(connect(test_config.database_path), test_config.migrations_dir)
    return test_config


@pytest.fixture
def client(config: Config) -> Iterator[TestClient]:
    with TestClient(create_app(config, FakeExtractor())) as test_client:
        yield test_client


@pytest.fixture
def loaded(client: TestClient) -> TestClient:
    ingest_dataset(client)
    return client
