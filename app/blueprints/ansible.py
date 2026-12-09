from flask import Blueprint, abort, current_app, render_template, request

from app.auth import login_required
from app.content_engine import FileContentRepository

ansible_bp = Blueprint("ansible", __name__, url_prefix="/ansible")


def _repo() -> FileContentRepository:
    return current_app.extensions["content_repo"]


@ansible_bp.route("")
@login_required
def list_ansible():
    repo = _repo()
    all_scripts = repo.list_ansible()

    q = request.args.get("q", "").strip()
    risk_level = request.args.get("risk_level", "").strip()
    target_env = request.args.get("target_env", "").strip()
    status = request.args.get("status", "").strip()

    items = repo.search(
        query=q,
        content_type="ansible",
        filters={"risk_level": risk_level, "target_env": target_env, "status": status},
    )

    env_opts = sorted({env for s in all_scripts for env in s.target_env})

    return render_template(
        "lists/ansible.html",
        items=items,
        q=q,
        selected_risk=risk_level,
        selected_env=target_env,
        selected_status=status,
        env_opts=env_opts,
        total_count=len(all_scripts),
    )


@ansible_bp.route("/<item_id>")
@login_required
def detail(item_id: str):
    item = _repo().get_item("ansible", item_id)
    if item is None:
        abort(404)
    return render_template(
        "detail/base_detail.html",
        item=item,
        item_type="ansible",
        type_label="Ansible 脚本",
        list_endpoint="ansible.list_ansible",
        partial_template="detail/partials/_ansible.html",
    )
