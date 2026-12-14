from pathlib import Path
from typing import Any
import bleach
import markdown
import yaml

SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

ALLOWED_TAGS = [
    "p", "br", "strong", "em", "code", "pre", "blockquote",
    "ul", "ol", "li", "h1", "h2", "h3", "h4", "h5", "h6",
    "table", "thead", "tbody", "tr", "th", "td", "hr", "a",
]
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "rel", "target"],
    "code": ["class"],
    "pre": ["class"],
}


def _add_external_link_attrs(
    attrs: dict[tuple[str | None, str], str], new: bool = False
) -> dict[tuple[str | None, str], str]:
    href = attrs.get((None, "href"), "")
    if href.startswith("http://") or href.startswith("https://"):
        attrs[(None, "rel")] = "noopener noreferrer"
        attrs[(None, "target")] = "_blank"
    return attrs


def render_safe_markdown(text: str) -> str:
    if not text.strip():
        return ""
    raw_html = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "nl2br"],
    )
    cleaned = bleach.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True,
    )
    return bleach.linkify(cleaned, callbacks=[_add_external_link_attrs], skip_tags=["pre", "code"])


def parse_markdown_frontmatter(file_path: Path) -> tuple[dict[str, Any], str]:
    """解析 Markdown 文件中的 YAML Front Matter 与正文。"""
    raw = file_path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise ValueError("文件必须以 YAML Front Matter ('---') 开头")

    parts = raw.split("---", 2)
    if len(parts) < 3:
        raise ValueError("YAML Front Matter 缺少结束分隔符 ('---')")

    fm_text = parts[1]
    body_text = parts[2].lstrip("\r\n")

    data = yaml.load(fm_text, Loader=SAFE_LOADER)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError("Front Matter 必须是 YAML 映射对象 (key: value)")

    return data, body_text
