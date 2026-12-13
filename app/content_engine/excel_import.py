from dataclasses import dataclass, field
from datetime import date, datetime
import io
import json
from pathlib import Path
import re
from typing import Any, BinaryIO
import zipfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pydantic import ValidationError
import yaml

from .models import BaseContentItem, MODEL_REGISTRY

LIST_FIELDS = {
    "tags",
    "allowed_groups",
    "arch",
    "platforms",
    "limitations",
    "target_env",
    "prerequisites",
    "regions",
    "applicable_scenarios",
    "use_cases",
}

BOOL_FIELDS = {"idempotent"}

RUNTIME_FIELDS = {"content_type", "source_path", "body_markdown", "body_html"}

# 各 Sheet 的列定义：(字段名, 中文说明/填法提示, 示例值)
SHEET_SPECS: dict[str, list[tuple[str, str, str]]] = {
    "images": [
        ("id", "必填，全局唯一 slug（小写字母/数字/-/_）", "redis-base"),
        ("title", "必填，展示名称", "Redis 7 缓存基线镜像"),
        ("summary", "必填，一句话用途说明", "内网 Redis 7 非 root 基线镜像"),
        ("tags", "必填，逗号分隔标签/版本号", "7.4-alpine, redis, cache"),
        ("owner", "必填，负责人或团队", "中间件团队"),
        ("status", "必填：active | beta | deprecated | planned", "active"),
        ("updated_at", "必填，日期 YYYY-MM-DD", "2026-12-10"),
        ("registry", "必填，镜像仓库地址（无则填 TODO）", "TODO: 内部 Harbor Registry 域名"),
        ("repository", "必填，仓库路径", "base/redis"),
        ("digest", "必填，镜像摘要（无则填 TODO）", "sha256:TODO_HARBOR_DIGEST_REDIS"),
        ("arch", "必填，逗号分隔架构", "linux/amd64, linux/arm64"),
        ("size", "必填，镜像大小", "42 MB"),
        ("base_image", "必填，基础镜像", "redis:7.4-alpine"),
        ("scan_status", "必填：passed | warning | failed | pending", "passed"),
        ("platforms", "必填，逗号分隔适用平台", "OpenShift, SKS, AKS"),
        ("pull_command", "必填，拉取命令", "docker pull TODO_REGISTRY/base/redis:7.4-alpine"),
        ("usage_notes", "必填，使用说明", "默认使用非 root 用户运行，监听 6379 端口。"),
        ("limitations", "选填，逗号或换行分隔限制说明", "禁止在生产无密码运行"),
        ("visibility", "选填：internal | restricted | public", "internal"),
        ("allowed_groups", "选填，逗号分隔权限组", ""),
        ("body_markdown", "选填，Markdown 详细正文", "## 使用示例\n\n```bash\ndocker run -d --name redis TODO_REGISTRY/base/redis:7.4-alpine\n```"),
    ],
    "ansible": [
        ("id", "必填，全局唯一 slug（小写字母/数字/-/_）", "restart-nginx"),
        ("title", "必填，脚本名称", "Nginx 配置校验与平滑重载"),
        ("summary", "必填，一句话说明", "校验 nginx -t 后执行平滑 reload"),
        ("tags", "必填，逗号分隔标签", "nginx, reload, change"),
        ("owner", "必填，负责人或团队", "SRE 稳定性团队"),
        ("status", "必填：active | beta | deprecated | planned", "active"),
        ("updated_at", "必填，日期 YYYY-MM-DD", "2026-12-10"),
        ("purpose", "必填，详细用途", "安全重载边缘节点 Nginx 配置，校验失败自动中止"),
        ("target_env", "必填，逗号分隔目标环境", "dev, staging, prod"),
        ("risk_level", "必填：readonly | change | destructive", "change"),
        ("parameters", "选填，JSON 或 YAML 数组格式", '[{"name":"target_group","type":"string","required":true,"default":"edge","description":"目标主机组"}]'),
        ("example_command", "必填，示例命令", "ansible-playbook -i inventory/staging playbooks/restart-nginx.yml"),
        ("prerequisites", "选填，逗号或换行分隔前置条件", "Ansible >= 2.15"),
        ("idempotent", "必填：true / false（或 是 / 否）", "true"),
        ("repo_url", "必填，GitLab 仓库地址（无则填 TODO）", "TODO: 内部 GitLab Ansible 仓库地址"),
        ("playbook", "必填，Playbook 相对路径", "playbooks/restart-nginx.yml"),
        ("limitations", "选填，逗号或换行分隔限制", "生产环境需走变更审批"),
        ("visibility", "选填：internal | restricted | public", "internal"),
        ("allowed_groups", "选填，逗号分隔权限组", ""),
        ("body_markdown", "选填，Markdown 详细正文", "## 注意事项\n\n执行前会先运行 `nginx -t`。"),
    ],
    "platforms": [
        ("id", "必填，全局唯一 slug（小写字母/数字/-/_）", "eks-example"),
        ("title", "必填，展示名称", "示例 Kubernetes 平台"),
        ("summary", "必填，一句话定位", "用于示例的托管 K8s 平台说明"),
        ("tags", "选填，逗号分隔标签", "kubernetes"),
        ("owner", "必填，负责团队", "容器平台团队"),
        ("status", "必填：active | beta | deprecated | planned", "planned"),
        ("updated_at", "必填，日期 YYYY-MM-DD", "2026-12-10"),
        ("platform_name", "必填，平台全称", "TODO: 平台全称"),
        ("vendor", "必填，厂商或团队", "TODO: 厂商名称"),
        ("version", "必填，平台版本", "TODO: 补充版本"),
        ("regions", "必填，逗号分隔可用区", "TODO: 补充区域"),
        ("cluster_request", "必填，集群/命名空间申请方式", "TODO: 工单入口"),
        ("namespace_quota", "必填，默认配额", "TODO: 默认配额"),
        ("ingress", "必填，Ingress 方案", "TODO: Ingress 说明"),
        ("storage", "必填，持久化存储方案", "TODO: StorageClass"),
        ("autoscaling", "必填，自动扩缩容能力", "HPA"),
        ("gpu", "必填，GPU 支持说明", "TODO: GPU 支持"),
        ("observability", "必填，日志与监控", "Prometheus + Loki"),
        ("backup", "必填，备份策略", "Velero"),
        ("cost_notes", "必填，成本说明", "TODO: 成本说明"),
        ("limitations", "必填，逗号或换行分隔限制", "TODO: 平台限制"),
        ("cli_login_command", "必填，CLI 登录命令", "TODO: CLI 登录命令"),
        ("applicable_scenarios", "选填，逗号或换行分隔适用场景", "常规无状态服务"),
        ("visibility", "选填：internal | restricted | public", "internal"),
        ("allowed_groups", "选填，逗号分隔权限组", ""),
        ("body_markdown", "选填，Markdown 详细正文", "## 接入指引\n\n请参考平台文档。"),
    ],
    "tools": [
        ("id", "必填，全局唯一 slug（小写字母/数字/-/_）", "nexus-repo"),
        ("title", "必填，工具名称", "Nexus 内部制品库"),
        ("summary", "必填，一句话说明", "Maven、npm、PyPI 私有代理与制品托管平台"),
        ("tags", "选填，逗号分隔标签", "artifacts, maven, pypi, npm"),
        ("owner", "必填，负责团队", "研发效能团队"),
        ("status", "必填：active | beta | deprecated | planned", "active"),
        ("updated_at", "必填，日期 YYYY-MM-DD", "2026-12-10"),
        ("category", "必填：ci_cd | registry | logging | monitoring | secrets | artifacts | ticketing | other", "artifacts"),
        ("purpose", "必填，核心用途", "缓存公网依赖并托管公司内部二方库、构建产物。"),
        ("entry_url", "必填，访问入口 URL（无则填 TODO）", "TODO: 内部 Nexus 入口 URL"),
        ("use_cases", "必填，逗号或换行分隔适用场景", "Java Maven 依赖拉取, Python PyPI 代理"),
        ("access_request", "必填，权限申请方式", "TODO: 效能工单申请发布账号"),
        ("limitations", "选填，逗号或换行分隔限制", "SNAPSHOT 制品默认保留 30 天"),
        ("docs_url", "必填，文档链接（无则填 TODO）", "TODO: Nexus 配置指南链接"),
        ("visibility", "选填：internal | restricted | public", "internal"),
        ("allowed_groups", "选填，逗号分隔权限组", ""),
        ("body_markdown", "选填，Markdown 详细正文", "## 配置说明\n\n请在构建工具中配置内网源。"),
    ],
}


@dataclass
class ExcelRowError:
    sheet: str
    row: int
    field: str
    message: str


@dataclass
class GeneratedEntry:
    content_type: str
    item_id: str
    rel_path: str
    markdown_text: str
    is_overwrite: bool = False


@dataclass
class ExcelImportResult:
    entries: list[GeneratedEntry] = field(default_factory=list)
    errors: list[ExcelRowError] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0


def generate_excel_template() -> bytes:
    """生成可供用户填写的标准化 Excel 导入模板（含说明 Sheet 与 4 个分类 Sheet）。"""
    wb = Workbook()

    # 首页说明 Sheet
    guide = wb.active
    guide.title = "填写说明"
    guide.append(["运维服务门户 - Excel 批量导入模板说明"])
    guide.append(["1. 请在下方对应的 Sheet（images / ansible / platforms / tools）中填写内容，不要修改第 1 行字段名。"])
    guide.append(["2. 第 2 行为字段填写提示，第 3 行为示例数据；导入时程序会自动忽略第 2 行，保留/修改或删除第 3 行示例后开始填写即可。"])
    guide.append(["3. 列表类字段（如 tags、arch、platforms、limitations 等）支持用英文逗号 ','、中文逗号 '，' 或单元格内换行分隔。"])
    guide.append(["4. 日期字段请使用 YYYY-MM-DD 格式（如 2026-12-10）。"])
    guide.append(["5. 校验通过后会生成标准 content/<type>/<id>.md 压缩包供下载，请将解压后的文件提交到 Git 仓库。"])
    guide.column_dimensions["A"].width = 110
    guide["A1"].font = Font(bold=True, size=13)

    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    hint_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    hint_font = Font(italic=True, color="475569", size=10)

    for sheet_name, cols in SHEET_SPECS.items():
        ws = wb.create_sheet(title=sheet_name)
        ws.append([c[0] for c in cols])
        ws.append([c[1] for c in cols])
        ws.append([c[2] for c in cols])

        for idx in range(1, len(cols) + 1):
            cell_h = ws.cell(row=1, column=idx)
            cell_h.fill = header_fill
            cell_h.font = header_font
            cell_h.alignment = Alignment(vertical="center")

            cell_hint = ws.cell(row=2, column=idx)
            cell_hint.fill = hint_fill
            cell_hint.font = hint_font
            cell_hint.alignment = Alignment(wrap_text=True, vertical="top")

            col_letter = ws.cell(row=1, column=idx).column_letter
            ws.column_dimensions[col_letter].width = 24

        ws.freeze_panes = "A3"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _split_list_cell(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    text = str(val).strip()
    if not text:
        return []
    parts = re.split(r"[,，\n\r]+", text)
    return [p.strip() for p in parts if p.strip()]


def _parse_bool_cell(val: Any) -> Any:
    if isinstance(val, bool):
        return val
    if val is None:
        return None
    text = str(val).strip().lower()
    if text in {"true", "1", "yes", "y", "是"}:
        return True
    if text in {"false", "0", "no", "n", "否"}:
        return False
    return val


def _parse_date_cell(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if val is None:
        return None
    return str(val).strip()


def _parse_parameters_cell(val: Any) -> Any:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    text = str(val).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
    except Exception:
        parsed = yaml.safe_load(text)
    return parsed


def _is_hint_row(row_dict: dict[str, Any]) -> bool:
    id_val = str(row_dict.get("id") or "").strip()
    return id_val.startswith("必填") or id_val.startswith("#")


def _dump_markdown_entry(frontmatter: dict[str, Any], body_markdown: str, fallback_title: str) -> str:
    clean_fm = {}
    for k, v in frontmatter.items():
        if k in RUNTIME_FIELDS:
            continue
        if isinstance(v, date):
            clean_fm[k] = v.isoformat()
        else:
            clean_fm[k] = v

    yaml_text = yaml.safe_dump(
        clean_fm,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    ).strip()

    body = (body_markdown or "").strip()
    if not body:
        body = f"## {fallback_title}\n\n（由 Excel 模板导入生成，可按需补充详细说明。）"

    return f"---\n{yaml_text}\n---\n\n{body}\n"


def convert_excel_to_zip(
    file_stream: BinaryIO,
    existing_items: dict[str, BaseContentItem],
    allow_overwrite: bool = False,
) -> tuple[ExcelImportResult, bytes | None]:
    """解析上传的 Excel，使用 Pydantic 模型校验并打包为 content/<type>/<id>.md zip。"""
    result = ExcelImportResult()

    try:
        wb = load_workbook(filename=file_stream, data_only=True, read_only=True)
    except Exception as exc:
        result.errors.append(
            ExcelRowError(sheet="(文件)", row=0, field="file", message=f"无法解析 Excel 文件，请确认是有效的 .xlsx 文件：{exc}")
        )
        return result, None

    matched_sheets = [name for name in wb.sheetnames if name in MODEL_REGISTRY]
    if not matched_sheets:
        result.errors.append(
            ExcelRowError(
                sheet="(工作簿)",
                row=0,
                field="sheets",
                message="未找到有效的分类 Sheet（需包含 images、ansible、platforms 或 tools 之一）",
            )
        )
        wb.close()
        return result, None

    seen_in_excel: dict[str, tuple[str, int]] = {}
    occupied_paths = {
        (entry.content_type, Path(entry.source_path).name.casefold()): entry.id
        for entry in existing_items.values()
    }

    for sheet_name in matched_sheets:
        ws = wb[sheet_name]
        model_cls = MODEL_REGISTRY[sheet_name]
        rows_iter = ws.iter_rows(values_only=True)

        header_row = next(rows_iter, None)
        if not header_row:
            continue

        headers = [str(h).strip() if h is not None else "" for h in header_row]
        if "id" not in headers:
            result.errors.append(
                ExcelRowError(sheet=sheet_name, row=1, field="id", message="第 1 行表头缺少必需列 `id`")
            )
            continue

        for row_idx, values in enumerate(rows_iter, start=2):
            if not values or all(v is None or str(v).strip() == "" for v in values):
                continue

            raw_dict: dict[str, Any] = {}
            for col_idx, col_name in enumerate(headers):
                if not col_name:
                    continue
                val = values[col_idx] if col_idx < len(values) else None
                raw_dict[col_name] = val

            # 跳过第 2 行中文提示行
            if row_idx == 2 and _is_hint_row(raw_dict):
                continue

            body_md = str(raw_dict.pop("body_markdown", "") or "").strip()

            # 预处理字段类型
            payload: dict[str, Any] = {}
            parse_failed = False
            for k, v in raw_dict.items():
                if k in LIST_FIELDS:
                    payload[k] = _split_list_cell(v)
                elif k in BOOL_FIELDS:
                    payload[k] = _parse_bool_cell(v)
                elif k == "updated_at":
                    payload[k] = _parse_date_cell(v)
                elif k == "parameters":
                    try:
                        payload[k] = _parse_parameters_cell(v)
                    except Exception as exc:
                        result.errors.append(
                            ExcelRowError(
                                sheet=sheet_name,
                                row=row_idx,
                                field="parameters",
                                message=f"parameters 格式错误（需为合法 JSON/YAML 数组）：{exc}",
                            )
                        )
                        parse_failed = True
                else:
                    if v is None or str(v).strip() == "":
                        # 选填字段不传空值让默认值生效；必填字段交给 Pydantic 报错
                        if k in {"visibility"}:
                            continue
                        payload[k] = "" if v is not None else None
                    else:
                        payload[k] = str(v).strip()

            if parse_failed:
                continue

            # 去除 None 以便触发 Pydantic 必填校验或默认值
            cleaned_payload = {k: v for k, v in payload.items() if v is not None}

            # Markdown 允许使用默认值，但 Excel 模板要求显式填写这些字段。
            required = ("status", "tags") if sheet_name == "ansible" else ("status",)
            missing = [key for key in required if not cleaned_payload.get(key)]
            for key in missing:
                cleaned_payload.pop(key, None)
                result.errors.append(ExcelRowError(sheet_name, row_idx, key, "必填字段不能为空"))

            try:
                item = model_cls.model_validate(cleaned_payload)
            except ValidationError as exc:
                for err in exc.errors():
                    loc = ".".join(str(x) for x in err["loc"]) or "root"
                    result.errors.append(
                        ExcelRowError(sheet=sheet_name, row=row_idx, field=loc, message=err["msg"])
                    )
                continue

            if missing:
                continue

            # Excel 内部 ID 唯一性检查
            if item.id in seen_in_excel:
                prev_sheet, prev_row = seen_in_excel[item.id]
                result.errors.append(
                    ExcelRowError(
                        sheet=sheet_name,
                        row=row_idx,
                        field="id",
                        message=f"ID `{item.id}` 与 Sheet `{prev_sheet}` 第 {prev_row} 行重复",
                    )
                )
                continue

            existing = existing_items.get(item.id)
            is_overwrite = existing is not None
            filename = f"{item.id}.md"
            if existing is not None:
                if existing.content_type != sheet_name:
                    result.errors.append(ExcelRowError(
                        sheet_name, row_idx, "id", f"ID `{item.id}` 属于 `{existing.content_type}`，禁止跨分类覆盖",
                    ))
                    continue
                if Path(existing.source_path).name != filename:
                    result.errors.append(ExcelRowError(
                        sheet_name, row_idx, "id", f"原文件 `{existing.source_path}` 与目标文件名 `{filename}` 不一致",
                    ))
                    continue
            owner_id = occupied_paths.get((sheet_name, filename.casefold()))
            if owner_id is not None and owner_id != item.id:
                result.errors.append(ExcelRowError(
                    sheet_name, row_idx, "id", f"目标文件 `{filename}` 已被 ID `{owner_id}` 占用",
                ))
                continue
            if is_overwrite and not allow_overwrite:
                result.errors.append(
                    ExcelRowError(
                        sheet=sheet_name,
                        row=row_idx,
                        field="id",
                        message=f"ID `{item.id}` 已存在于线上内容中；如需覆盖请勾选「允许覆盖已有条目」",
                    )
                )
                continue

            seen_in_excel[item.id] = (sheet_name, row_idx)

            fm_dict = item.model_dump()
            md_text = _dump_markdown_entry(fm_dict, body_md, item.title)
            rel_path = f"content/{sheet_name}/{filename}"
            result.entries.append(
                GeneratedEntry(
                    content_type=sheet_name,
                    item_id=item.id,
                    rel_path=rel_path,
                    markdown_text=md_text,
                    is_overwrite=is_overwrite,
                )
            )

    wb.close()

    if not result.entries and not result.errors:
        result.errors.append(
            ExcelRowError(sheet="(工作簿)", row=0, field="rows", message="Excel 中未检测到任何待导入的数据行")
        )

    if not result.ok:
        return result, None

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for entry in result.entries:
            zf.writestr(entry.rel_path, entry.markdown_text.encode("utf-8"))
    zip_buf.seek(0)
    return result, zip_buf.getvalue()
