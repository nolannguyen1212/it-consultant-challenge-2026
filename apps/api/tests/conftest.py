from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lookout.api.app import create_app
from lookout.emails.extraction import RecordedExtractor
from lookout.ingest.adapter import read_source_files
from lookout.ingest.source_repository import save_source_data
from lookout.service import Lookout, reset_demo
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect, migrate
from lookout.shared.model import SourceData


@pytest.fixture
def config(tmp_path: Path) -> Config:
    test_config = replace(load_config(), database_path=tmp_path / "test.db", email_reader_mode="recorded")
    connection = connect(test_config.database_path)
    migrate(connection, test_config.migrations_dir)
    save_source_data(connection, read_source_files(test_config.seed_dir))
    reset_demo(connection)
    return test_config


@pytest.fixture
def service(config: Config) -> Lookout:
    return Lookout(connect(config.database_path), RecordedExtractor(config.seed_dir / "recorded-extractions.json"))


@pytest.fixture
def source(service: Lookout) -> SourceData:
    return service.source()


@pytest.fixture
def client(config: Config) -> Iterator[TestClient]:
    with TestClient(create_app(config)) as test_client:
        yield test_client
