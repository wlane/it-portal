from flask import Blueprint, abort, current_app, render_template, request

from app.auth import login_required
from app.content_engine import FileContentRepository

images_bp = Blueprint("images", __name__, url_prefix="/images")


def _repo() -> FileContentRepository:
    return current_app.extensions["content_repo"]


@images_bp.route("")
@login_required
def list_images():
    repo = _repo()
    all_images = repo.list_images()

    q = request.args.get("q", "").strip()
    platform = request.args.get("platform", "").strip()
    arch = request.args.get("arch", "").strip()
    status = request.args.get("status", "").strip()

    items = repo.search(
        query=q,
        content_type="images",
        filters={"platform": platform, "arch": arch, "status": status},
    )

    platforms_opts = sorted({p for img in all_images for p in img.platforms})
    arch_opts = sorted({a for img in all_images for a in img.arch})

    return render_template(
        "lists/images.html",
        items=items,
        q=q,
        selected_platform=platform,
        selected_arch=arch,
        selected_status=status,
        platforms_opts=platforms_opts,
        arch_opts=arch_opts,
        total_count=len(all_images),
    )


@images_bp.route("/<item_id>")
@login_required
def detail(item_id: str):
    item = _repo().get_item("images", item_id)
    if item is None:
        abort(404)
    return render_template(
        "detail/base_detail.html",
        item=item,
        item_type="images",
        type_label="容器镜像",
        list_endpoint="images.list_images",
        partial_template="detail/partials/_image.html",
    )
