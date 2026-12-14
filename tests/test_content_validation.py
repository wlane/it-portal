from pathlib import Path
import pytest

from app import create_app
from app.content_engine import ContentValidationError, FileContentRepository
from config import TestingConfig


def test_real_content_validates():
    content_dir = Path(__file__).resolve().parent.parent / "content"
    repo = FileContentRepository(content_dir)
    repo.reload()
    assert repo.is_ready()
    assert len(repo.list_images()) >= 3
    assert len(repo.list_ansible()) >= 3
    assert len(repo.list_platforms()) >= 3
    assert len(repo.list_tools()) >= 4


def test_reload_refreshes_search_and_recent_only_after_validation(temp_content_dir: Path):
    repo = FileContentRepository(temp_content_dir)
    repo.reload()
    image = temp_content_dir / "images" / "nginx-base.md"
    original = image.read_text(encoding="utf-8")
    image.write_text("invalid", encoding="utf-8")
    with pytest.raises(ContentValidationError):
        repo.reload()
    assert repo.search("nginx-base", "images")

    image.write_text(original.replace("nginx-base", "fresh-example"), encoding="utf-8")
    repo.reload()
    assert not repo.search("nginx-base", "images")
    assert [item.id for item in repo.search(" FRESH-EXAMPLE ")] == ["fresh-example"]
    assert repo.recent_items(100) == repo.search()


def test_missing_field_reports_file_and_field(temp_content_dir: Path):
    bad_file = temp_content_dir / "images" / "broken.md"
    bad_file.write_text(
        "---\nid: broken-img\ntitle: Broken\nsummary: test\nowner: ops\nupdated_at: 2026-12-09\n---\n",
        encoding="utf-8",
    )
    repo = FileContentRepository(temp_content_dir)
    with pytest.raises(ContentValidationError) as exc_info:
        repo.reload()

    msg = str(exc_info.value)
    assert "broken.md" in msg
    assert "registry" in msg


def test_duplicate_id_reports_file_and_field(temp_content_dir: Path):
    dup_file = temp_content_dir / "images" / "nginx-dup.md"
    orig = (temp_content_dir / "images" / "nginx-base.md").read_text(encoding="utf-8")
    dup_file.write_text(orig, encoding="utf-8")

    repo = FileContentRepository(temp_content_dir)
    with pytest.raises(ContentValidationError) as exc_info:
        repo.reload()

    msg = str(exc_info.value)
    assert "nginx-dup.md" in msg
    assert "id" in msg


def test_add_new_image_file_auto_registers_routes(temp_content_dir: Path):
    redis_file = temp_content_dir / "images" / "redis.md"
    redis_file.write_text(
        """---
id: redis
title: "Redis 7 基线镜像"
summary: "内网缓存基线镜像"
tags:
  - "7.4-alpine"
  - redis
owner: "中间件团队"
status: active
updated_at: 2026-12-09
registry: "TODO_REGISTRY"
repository: "base/redis"
digest: "sha256:TODO"
arch:
  - linux/amd64
size: "42 MB"
base_image: "redis:7.4-alpine"
scan_status: passed
platforms:
  - SKS
pull_command: "docker pull TODO_REGISTRY/base/redis:7.4-alpine"
usage_notes: "仅供测试环境快速拉起"
---
## Redis 说明
""",
        encoding="utf-8",
    )

    class TempConfig(TestingConfig):
        CONTENT_DIR = temp_content_dir

    app = create_app(TempConfig)
    client = app.test_client()

    list_resp = client.get("/images")
    assert list_resp.status_code == 200
    assert "Redis 7 基线镜像" in list_resp.get_data(as_text=True)

    detail_resp = client.get("/images/redis")
    assert detail_resp.status_code == 200
    assert "Redis 7 基线镜像" in detail_resp.get_data(as_text=True)
