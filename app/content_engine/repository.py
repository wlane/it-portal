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
from .parser import parse_markdown_frontmatter, render_safe_markdown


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
        self._items: dict[str, list[BaseContentItem]] = {k: [] for k in MODEL_REGISTRY}
        self._index: dict[str, dict[str, BaseContentItem]] = {k: {} for k in MODEL_REGISTRY}
        self._categories = CategoriesConfig()
        self._ready = False

    def reload(self) -> None:
        errors: list[dict[str, str]] = []
        new_items: dict[str, list[BaseContentItem]] = {k: [] for k in MODEL_REGISTRY}
        new_index: dict[str, dict[str, BaseContentItem]] = {k: {} for k in MODEL_REGISTRY}

        if not self.content_dir.exists():
            raise ContentValidationError(
                [{"file": str(self.content_dir), "field": "content_dir", "message": "内容目录不存在"}]
            )

        cat_file = self.content_dir / "categories.yaml"
        new_categories = CategoriesConfig()
        if cat_file.exists():
            try:
                raw_cat = yaml.safe_load(cat_file.read_text(encoding="utf-8")) or {}
                new_categories = CategoriesConfig.model_validate(raw_cat)
            except ValidationError as exc:
                for err in exc.errors():
                    loc = ".".join(str(x) for x in err["loc"]) or "root"
                    errors.append({"file": str(cat_file), "field": loc, "message": err["msg"]})
            except Exception as exc:
                errors.append({"file": str(cat_file), "field": "yaml", "message": str(exc)})

        seen_global_ids: dict[str, str] = {}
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

                if item.id in new_index[content_type]:
                    dup_file = new_index[content_type][item.id].source_path
                    errors.append(
                        {
                            "file": rel_path,
                            "field": "id",
                            "message": f"ID `{item.id}` 与 `{dup_file}` 重复",
                        }
                    )
                    continue
                if item.id in seen_global_ids:
                    errors.append(
                        {
                            "file": rel_path,
                            "field": "id",
                            "message": f"ID `{item.id}` 与 `{seen_global_ids[item.id]}` 全局重复",
                        }
                    )
                    continue

                seen_global_ids[item.id] = rel_path
                item.content_type = content_type
                item.source_path = rel_path
                item.body_markdown = body_md
                item.body_html = render_safe_markdown(body_md)

                new_items[content_type].append(item)
                new_index[content_type][item.id] = item

        if errors:
            raise ContentValidationError(errors)

        for content_type in new_items:
            new_items[content_type].sort(key=lambda x: (-x.updated_at.toordinal(), x.title.lower()))

        self._items = new_items
        self._index = new_index
        self._categories = new_categories
        self._ready = True

    def is_ready(self) -> bool:
        return self._ready

    def get_categories_config(self) -> CategoriesConfig:
        return self._categories

    def list_items(self, content_type: str) -> list[BaseContentItem]:
        return list(self._items.get(content_type, []))

    def list_images(self) -> list[ImageItem]:
        return list(self._items.get("images", []))  # type: ignore[return-value]

    def list_ansible(self) -> list[AnsibleItem]:
        return list(self._items.get("ansible", []))  # type: ignore[return-value]

    def list_platforms(self) -> list[PlatformItem]:
        return list(self._items.get("platforms", []))  # type: ignore[return-value]

    def list_tools(self) -> list[ToolItem]:
        return list(self._items.get("tools", []))  # type: ignore[return-value]

    def get_item(self, content_type: str, item_id: str) -> BaseContentItem | None:
        return self._index.get(content_type, {}).get(item_id)

    def recent_items(self, limit: int = 6) -> list[BaseContentItem]:
        all_items: list[BaseContentItem] = []
        for items in self._items.values():
            all_items.extend(items)
        all_items.sort(key=lambda x: (-x.updated_at.toordinal(), x.title.lower()))
        return all_items[:limit]

    def search(
        self,
        query: str = "",
        content_type: str = "",
        filters: dict[str, str] | None = None,
    ) -> list[BaseContentItem]:
        filters = filters or {}
        q = query.strip().lower()

        target_types = [content_type] if content_type else list(MODEL_REGISTRY)
        for key, required_type in (
            ("platform", "images"), ("arch", "images"),
            ("risk_level", "ansible"), ("target_env", "ansible"),
            ("category", "tools"),
        ):
            if filters.get(key, "").strip():
                target_types = [ctype for ctype in target_types if ctype == required_type]
        results: list[BaseContentItem] = []

        for ctype in target_types:
            for item in self._items.get(ctype, []):
                if q and not self._matches_query(item, q):
                    continue
                if not self._matches_filters(item, filters):
                    continue
                results.append(item)

        results.sort(key=lambda x: (-x.updated_at.toordinal(), x.title.lower()))
        return results

    @staticmethod
    def _matches_query(item: BaseContentItem, q: str) -> bool:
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

        haystack = " ".join(haystack_parts).lower()
        return q in haystack

    @staticmethod
    def _matches_filters(item: BaseContentItem, filters: dict[str, str]) -> bool:
        status = filters.get("status", "").strip()
        if status and item.status != status:
            return False

        if isinstance(item, ImageItem):
            platform = filters.get("platform", "").strip().lower()
            arch = filters.get("arch", "").strip().lower()
            if platform and platform not in [p.lower() for p in item.platforms]:
                return False
            if arch and arch not in [a.lower() for a in item.arch]:
                return False

        elif isinstance(item, AnsibleItem):
            risk = filters.get("risk_level", "").strip()
            env = filters.get("target_env", "").strip().lower()
            if risk and item.risk_level != risk:
                return False
            if env and env not in [e.lower() for e in item.target_env]:
                return False

        elif isinstance(item, ToolItem):
            category = filters.get("category", "").strip()
            if category and item.category != category:
                return False

        return True
