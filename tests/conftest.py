from pathlib import Path
import shutil
import pytest

from app import create_app
from config import TestingConfig


@pytest.fixture()
def app():
    application = create_app(TestingConfig)
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def temp_content_dir(tmp_path: Path) -> Path:
    src = Path(__file__).resolve().parent.parent / "content"
    dst = tmp_path / "content"
    shutil.copytree(src, dst)
    return dst
