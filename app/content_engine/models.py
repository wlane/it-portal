from datetime import date
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


class ContentValidationError(Exception):
    """内容校验异常，包含具体文件路径与字段名。"""

    def __init__(self, errors: list[dict[str, str]]) -> None:
        self.errors = errors
        lines = [f"- [{e['file']}] 字段 `{e['field']}`: {e['message']}" for e in errors]
        super().__init__("内容校验失败:\n" + "\n".join(lines))


class BaseContentItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, description="条目唯一标识 (URL slug)")
    title: str = Field(..., min_length=1, description="展示名称")
    summary: str = Field(..., min_length=1, description="简短用途说明")
    tags: list[str] = Field(default_factory=list)
    owner: str = Field(..., min_length=1, description="负责人或团队")
    status: Literal["active", "beta", "deprecated", "planned"] = "active"
    updated_at: date = Field(..., description="最后更新日期 YYYY-MM-DD")

    # 预留权限控制字段（当前不做过滤，未来接 SSO 后启用）
    visibility: Literal["internal", "restricted", "public"] = "internal"
    allowed_groups: list[str] = Field(default_factory=list)

    # 运行时填充
    content_type: str = ""
    source_path: str = ""
    body_markdown: str = ""
    body_html: str = ""

    @field_validator("id")
    @classmethod
    def validate_slug(cls, v: str) -> str:
        if not SLUG_PATTERN.match(v):
            raise ValueError("id 只能包含小写字母、数字、连字符(-)或下划线(_)")
        return v


class ImageItem(BaseContentItem):
    registry: str = Field(..., min_length=1)
    repository: str = Field(..., min_length=1)
    tags: list[str] = Field(..., min_length=1)
    digest: str = Field(..., min_length=1)
    arch: list[str] = Field(..., min_length=1)
    size: str = Field(..., min_length=1)
    base_image: str = Field(..., min_length=1)
    scan_status: Literal["passed", "warning", "failed", "pending"]
    platforms: list[str] = Field(..., min_length=1)
    pull_command: str = Field(..., min_length=1)
    usage_notes: str = Field(..., min_length=1)
    limitations: list[str] = Field(default_factory=list)


class AnsibleParam(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    type: str = Field(default="string")
    required: bool = False
    default: str = ""
    description: str = Field(..., min_length=1)


class AnsibleItem(BaseContentItem):
    purpose: str = Field(..., min_length=1)
    target_env: list[str] = Field(..., min_length=1)
    risk_level: Literal["readonly", "change", "destructive"]
    parameters: list[AnsibleParam] = Field(default_factory=list)
    example_command: str = Field(..., min_length=1)
    prerequisites: list[str] = Field(default_factory=list)
    idempotent: bool
    repo_url: str = Field(..., min_length=1)
    playbook: str = Field(..., min_length=1)
    limitations: list[str] = Field(default_factory=list)


class PlatformItem(BaseContentItem):
    platform_name: str = Field(..., min_length=1)
    vendor: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    regions: list[str] = Field(..., min_length=1)
    cluster_request: str = Field(..., min_length=1)
    namespace_quota: str = Field(..., min_length=1)
    ingress: str = Field(..., min_length=1)
    storage: str = Field(..., min_length=1)
    autoscaling: str = Field(..., min_length=1)
    gpu: str = Field(..., min_length=1)
    observability: str = Field(..., min_length=1)
    backup: str = Field(..., min_length=1)
    cost_notes: str = Field(..., min_length=1)
    limitations: list[str] = Field(..., min_length=1)
    cli_login_command: str = Field(..., min_length=1)
    applicable_scenarios: list[str] = Field(default_factory=list)


class ToolItem(BaseContentItem):
    category: Literal[
        "ci_cd",
        "registry",
        "logging",
        "monitoring",
        "secrets",
        "artifacts",
        "ticketing",
        "other",
    ]
    purpose: str = Field(..., min_length=1)
    entry_url: str = Field(..., min_length=1)
    use_cases: list[str] = Field(..., min_length=1)
    access_request: str = Field(..., min_length=1)
    limitations: list[str] = Field(default_factory=list)
    docs_url: str = Field(..., min_length=1)


class CategoryMeta(BaseModel):
    key: str
    name: str
    description: str
    route: str
    icon: str = "grid"


class AnnouncementItem(BaseModel):
    date: str
    level: Literal["info", "warning", "important"] = "info"
    title: str
    content: str


class ChangelogEntry(BaseModel):
    date: str
    version: str
    title: str
    changes: list[str]


class FaqItem(BaseModel):
    question: str
    answer: str
    category: str = "通用"


class CategoriesConfig(BaseModel):
    categories: list[CategoryMeta] = Field(default_factory=list)
    announcements: list[AnnouncementItem] = Field(default_factory=list)
    changelog: list[ChangelogEntry] = Field(default_factory=list)
    faqs: list[FaqItem] = Field(default_factory=list)


MODEL_REGISTRY: dict[str, type[BaseContentItem]] = {
    "images": ImageItem,
    "ansible": AnsibleItem,
    "platforms": PlatformItem,
    "tools": ToolItem,
}
