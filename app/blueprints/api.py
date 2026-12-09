from flask import Blueprint, current_app, jsonify, request, url_for

from app.auth import login_required
from app.content_engine import FileContentRepository

api_bp = Blueprint("api", __name__, url_prefix="/api")

TYPE_TO_DETAIL_ENDPOINT = {
    "images": "images.detail",
    "ansible": "ansible.detail",
    "platforms": "platforms.detail",
    "tools": "tools.detail",
}

TYPE_LABELS = {
    "images": "容器镜像",
    "ansible": "Ansible 脚本",
    "platforms": "Kubernetes 平台",
    "tools": "平台工具",
}


@api_bp.route("/search")
@login_required
def search():
    repo: FileContentRepository = current_app.extensions["content_repo"]
    q = request.args.get("q", "").strip()
    content_type = request.args.get("type", "").strip()

    filters = {
        "status": request.args.get("status", "").strip(),
        "platform": request.args.get("platform", "").strip(),
        "arch": request.args.get("arch", "").strip(),
        "risk_level": request.args.get("risk_level", "").strip(),
        "target_env": request.args.get("target_env", "").strip(),
        "category": request.args.get("category", "").strip(),
    }

    items = repo.search(query=q, content_type=content_type, filters=filters)
    payload = [
        {
            "id": item.id,
            "type": item.content_type,
            "type_label": TYPE_LABELS.get(item.content_type, item.content_type),
            "title": item.title,
            "summary": item.summary,
            "tags": item.tags,
            "owner": item.owner,
            "status": item.status,
            "updated_at": item.updated_at.isoformat(),
            "url": url_for(TYPE_TO_DETAIL_ENDPOINT[item.content_type], item_id=item.id),
        }
        for item in items
    ]

    return jsonify({"query": q, "type": content_type, "count": len(payload), "items": payload})
