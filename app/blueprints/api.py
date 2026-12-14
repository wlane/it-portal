from flask import Blueprint, current_app, jsonify, request, url_for

from app.auth import login_required
from app.content_engine import FileContentRepository
from app.content_engine.models import MODEL_REGISTRY

api_bp = Blueprint("api", __name__, url_prefix="/api")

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
    if content_type and content_type not in MODEL_REGISTRY:
        return jsonify({"error": "无效的服务分类 type", "allowed_types": list(MODEL_REGISTRY)}), 400

    limit = request.args.get("limit", type=int)
    if "limit" in request.args and (limit is None or limit < 1):
        return jsonify({"error": "limit 必须为正整数"}), 400

    filters = {
        key: request.args[key]
        for key in ("status", "platform", "arch", "risk_level", "target_env", "category")
        if key in request.args
    }

    items = repo.search(query=q, content_type=content_type, filters=filters)
    count = len(items)
    if limit is not None:
        items = items[:limit]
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
            "url": url_for(f"{item.content_type}.detail", item_id=item.id),
        }
        for item in items
    ]

    return jsonify({"query": q, "type": content_type, "count": count, "items": payload})
