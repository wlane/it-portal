from abc import ABC, abstractmethod
from pathlib import Path
from pydantic import ValidationError
import yaml

from .models import (
    AnsibleItem,
    BaseContentItem,
    CategoriesConfig,
    ContentValidationError,
    ImageItem,
    MODEL_REGISTRY,
    PlatformItem,
    ToolItem,
)
from .parser import SAFE_LOADER, parse_markdown_frontmatter, render_safe_markdown


class ContentRepository(ABC):
    """内容仓库抽象接口，后续可替换为数据库/API 实现。"""

    @abstractmethod
    def reload(self) -> None:
        ...

    @abstractmethod
    def get_categories_config(self) -> CategoriesConfig:
        ...

    @abstractmethod
    def list_items(self, content_type: str) -> list[BaseContentItem]:
        ...

    @abstractmethod
    def get_item(self, content_type: str, item_id: str) -> BaseContentItem | None:
        ...

    @abstractmethod
    def search(
        self,
        query: str = "",
        content_type: str = "",
        filters: dict[str, str] | None = None,
    ) -> list[BaseContentItem]:
        ...

    @abstractmethod
    def is_ready(self) -> bool:
        ...


class FileContentRepository(ContentRepository):
    """基于本地 content/ 目录的文件内容仓库，启动时加载到内存。"""

    def __init__(self, content_dir: Path) -> None:
        self.content_dir = Path(content_dir)
        self._search_rows: dict[str, list[tuple[BaseContentItem, str]]] = {}
        self._index: dict[str, dict[str, BaseContentItem]] = {k: {} for k in MODEL_REGISTRY}
        self._categories = CategoriesConfig()
        self._ready = False

    def reload(self) -> None:
        errors: list[dict[str, str]] = []
        items_by_id: dict[str, BaseContentItem] = {}

        if not self.content_dir.exists():
            raise ContentValidationError(
                [{"file": str(self.content_dir), "field": "content_dir", "message": "内容目录不存在"}]
            )

        cat_file = self.content_dir / "categories.yaml"
        new_categories = CategoriesConfig()
        if cat_file.exists():
            try:
                raw_cat = yaml.load(cat_file.read_text(encoding="utf-8"), Loader=SAFE_LOADER) or {}
                new_categories = CategoriesConfig.model_validate(raw_cat)
            except ValidationError as exc:
                for err in exc.errors():
                    loc = ".".join(str(x) for x in err["loc"]) or "root"
                    errors.append({"file": str(cat_file), "field": loc, "message": err["msg"]})
            except Exception as exc:
                errors.append({"file": str(cat_file), "field": "yaml", "message": str(exc)})

        for content_type, model_cls in MODEL_REGISTRY.items():
            type_dir = self.content_dir / content_type
            if not type_dir.exists():
                continue

            for md_file in sorted(type_dir.glob("*.md")):
                rel_path = (
                    str(md_file.relative_to(self.content_dir.parent))
                    if self.content_dir.parent in md_file.parents
                    else str(md_file)
                )
                try:
                    fm_data, body_md = parse_markdown_frontmatter(md_file)
                except Exception as exc:
                    errors.append({"file": rel_path, "field": "frontmatter", "message": str(exc)})
                    continue

                try:
                    item = model_cls.model_validate(fm_data)
                except ValidationError as exc:
                    for err in exc.errors():
                        loc = ".".join(str(x) for x in err["loc"]) or "root"
                        errors.append({"file": rel_path, "field": loc, "message": err["msg"]})
                    continue

                previous = items_by_id.get(item.id)
                if previous is not None:
                    reason = "重复" if previous.content_type == content_type else "全局重复"
                    errors.append(
                        {
                            "file": rel_path,
                            "field": "id",
                            "message": f"ID `{item.id}` 与 `{previous.source_path}` {reason}",
                        }
                    )
                    continue

                item.content_type = content_type
                item.source_path = rel_path
                item.body_markdown = body_md
                item.body_html = render_safe_markdown(body_md)

                items_by_id[item.id] = item

        if errors:
            raise ContentValidationError(errors)

        new_index: dict[str, dict[str, BaseContentItem]] = {k: {} for k in MODEL_REGISTRY}
        rows: dict[str, list[tuple[BaseContentItem, str]]] = {k: [] for k in MODEL_REGISTRY}
        rows[""] = []  # 空分类对应全局搜索，分类索引沿用相同顺序。
        for item in sorted(items_by_id.values(), key=lambda x: (-x.updated_at.toordinal(), x.title.lower())):
            new_index[item.content_type][item.id] = item
            row = (item, self._search_text(item))
            rows[""].append(row)
            rows[item.content_type].append(row)

        self._search_rows = rows
        self._index = new_index
        self._categories = new_categories
        self._ready = True

    def is_ready(self) -> bool:
        return self._ready

    def get_categories_config(self) -> CategoriesConfig:
        return self._categories

    def list_items(self, content_type: str) -> list[BaseContentItem]:
        return list(self._index.get(content_type, {}).values())

    def item_counts(self) -> dict[str, int]:
        return {key: len(items) for key, items in self._index.items()}

    def list_images(self) -> list[ImageItem]:
        return self.list_items("images")  # type: ignore[return-value]

    def list_ansible(self) -> list[AnsibleItem]:
        return self.list_items("ansible")  # type: ignore[return-value]

    def list_platforms(self) -> list[PlatformItem]:
        return self.list_items("platforms")  # type: ignore[return-value]

    def list_tools(self) -> list[ToolItem]:
        return self.list_items("tools")  # type: ignore[return-value]

    def get_item(self, content_type: str, item_id: str) -> BaseContentItem | None:
        return self._index.get(content_type, {}).get(item_id)

    def recent_items(self, limit: int = 6) -> list[BaseContentItem]:
        return [item for item, _ in self._search_rows.get("", [])[:limit]]

    def search(
        self,
        query: str = "",
        content_type: str = "",
        filters: dict[str, str] | None = None,
    ) -> list[BaseContentItem]:
        filters = {k: v.strip() for k, v in (filters or {}).items() if v.strip()}
        q = query.strip().lower()

        for key, required_type in (
            ("platform", "images"), ("arch", "images"),
            ("risk_level", "ansible"), ("target_env", "ansible"),
            ("category", "tools"),
        ):
            if key in filters:
                if content_type and content_type != required_type:
                    return []
                content_type = required_type
        return [
            item for item, text in self._search_rows.get(content_type, [])
            if (not q or q in text) and (not filters or self._matches_filters(item, filters))
        ]

    @staticmethod
    def _search_text(item: BaseContentItem) -> str:
        haystack_parts = [
            item.id,
            item.title,
            item.summary,
            item.owner,
            " ".join(item.tags),
        ]
        if isinstance(item, ImageItem):
            haystack_parts.extend([item.repository, item.base_image, " ".join(item.platforms), " ".join(item.arch)])
        elif isinstance(item, AnsibleItem):
            haystack_parts.extend([item.purpose, item.playbook, " ".join(item.target_env), item.risk_level])
        elif isinstance(item, PlatformItem):
            haystack_parts.extend([item.platform_name, item.vendor, item.version, " ".join(item.applicable_scenarios)])
        elif isinstance(item, ToolItem):
            haystack_parts.extend([item.purpose, item.category, " ".join(item.use_cases)])

        return " ".join(haystack_parts).lower()

    @staticmethod
    def _matches_filters(item: BaseContentItem, filters: dict[str, str]) -> bool:
        status = filters.get("status")
        if status and item.status != status:
            return False

        if isinstance(item, ImageItem):
            platform = filters.get("platform", "").lower()
            arch = filters.get("arch", "").lower()
            if platform and platform not in [p.lower() for p in item.platforms]:
                return False
            if arch and arch not in [a.lower() for a in item.arch]:
                return False

        elif isinstance(item, AnsibleItem):
            risk = filters.get("risk_level")
            env = filters.get("target_env", "").lower()
            if risk and item.risk_level != risk:
                return False
            if env and env not in [e.lower() for e in item.target_env]:
                return False

        elif isinstance(item, ToolItem):
            category = filters.get("category")
            if category and item.category != category:
                return False

        return True
