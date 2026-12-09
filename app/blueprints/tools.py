from flask import Blueprint, abort, current_app, render_template, request

from app.auth import login_required
from app.content_engine import FileContentRepository

tools_bp = Blueprint("tools", __name__, url_prefix="/tools")

TOOL_CATEGORY_LABELS = {
    "ci_cd": "CI/CD",
    "registry": "镜像仓库",
    "logging": "日志平台",
    "monitoring": "监控告警",
    "secrets": "密钥管理",
    "artifacts": "制品库",
    "ticketing": "工单系统",
    "other": "其他工具",
}


def _repo() -> FileContentRepository:
    return current_app.extensions["content_repo"]


@tools_bp.route("")
@login_required
def list_tools():
    repo = _repo()
    all_tools = repo.list_tools()

    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()

    items = repo.search(
        query=q,
        content_type="tools",
        filters={"category": category, "status": status},
    )

    category_opts = sorted({t.category for t in all_tools})

    return render_template(
        "lists/tools.html",
        items=items,
        q=q,
        selected_category=category,
        selected_status=status,
        category_opts=category_opts,
        category_labels=TOOL_CATEGORY_LABELS,
        total_count=len(all_tools),
    )


@tools_bp.route("/<item_id>")
@login_required
def detail(item_id: str):
    item = _repo().get_item("tools", item_id)
    if item is None:
        abort(404)
    return render_template(
        "detail/base_detail.html",
        item=item,
        item_type="tools",
        type_label="平台工具",
        list_endpoint="tools.list_tools",
        partial_template="detail/partials/_tool.html",
        category_labels=TOOL_CATEGORY_LABELS,
    )
