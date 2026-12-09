from flask import Blueprint, abort, current_app, render_template, request

from app.auth import login_required
from app.content_engine import FileContentRepository

platforms_bp = Blueprint("platforms", __name__, url_prefix="/platforms")


def _repo() -> FileContentRepository:
    return current_app.extensions["content_repo"]


@platforms_bp.route("")
@login_required
def list_platforms():
    repo = _repo()
    all_platforms = repo.list_platforms()

    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    items = repo.search(query=q, content_type="platforms", filters={"status": status})

    return render_template(
        "lists/platforms.html",
        items=items,
        comparison_items=all_platforms,
        q=q,
        selected_status=status,
        total_count=len(all_platforms),
    )


@platforms_bp.route("/<item_id>")
@login_required
def detail(item_id: str):
    item = _repo().get_item("platforms", item_id)
    if item is None:
        abort(404)
    return render_template(
        "detail/base_detail.html",
        item=item,
        item_type="platforms",
        type_label="Kubernetes 平台",
        list_endpoint="platforms.list_platforms",
        partial_template="detail/partials/_platform.html",
    )
