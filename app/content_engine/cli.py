import click
from flask import current_app
from flask.cli import AppGroup

from .models import ContentValidationError
from .repository import FileContentRepository

content_cli = AppGroup("content", help="内容校验与管理命令")


@content_cli.command("validate")
def validate_content() -> None:
    """扫描并校验 content/ 目录下所有 YAML 与 Markdown 内容。"""
    content_dir = current_app.config["CONTENT_DIR"]
    repo = FileContentRepository(content_dir)
    try:
        repo.reload()
    except ContentValidationError as exc:
        click.secho("内容校验失败：", fg="red", bold=True, err=True)
        for err in exc.errors:
            click.secho(
                f"  - 文件: {err['file']} | 字段: {err['field']} | 错误: {err['message']}",
                fg="red",
                err=True,
            )
        raise SystemExit(1)

    counts = {
        "images": len(repo.list_items("images")),
        "ansible": len(repo.list_items("ansible")),
        "platforms": len(repo.list_items("platforms")),
        "tools": len(repo.list_items("tools")),
    }
    total = sum(counts.values())
    click.secho(f"内容校验通过！共加载 {total} 个条目：{counts}", fg="green", bold=True)
