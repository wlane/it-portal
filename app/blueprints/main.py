from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length

from app.auth import login_required
from app.content_engine import FileContentRepository

main_bp = Blueprint("main", __name__)


class FeedbackForm(FlaskForm):
    category = SelectField(
        "反馈类型",
        choices=[
            ("missing_doc", "文档缺失或内容过时"),
            ("new_service", "申请新增镜像/脚本/工具"),
            ("bug", "门户页面问题"),
            ("other", "其他建议"),
        ],
    )
    title = StringField("标题", validators=[DataRequired(message="请填写标题"), Length(max=120)])
    detail = TextAreaField("详细说明", validators=[DataRequired(message="请填写详细说明"), Length(max=2000)])


def _repo() -> FileContentRepository:
    return current_app.extensions["content_repo"]


@main_bp.route("/")
@login_required
def index():
    repo = _repo()
    cfg = repo.get_categories_config()
    counts = {
        "images": len(repo.list_items("images")),
        "ansible": len(repo.list_items("ansible")),
        "platforms": len(repo.list_items("platforms")),
        "tools": len(repo.list_items("tools")),
    }
    return render_template(
        "main/index.html",
        categories=cfg.categories,
        announcements=cfg.announcements,
        counts=counts,
        recent_items=repo.recent_items(limit=6),
    )


@main_bp.route("/catalog")
@login_required
def catalog():
    repo = _repo()
    q = request.args.get("q", "").strip()
    ctype = request.args.get("type", "").strip()
    results = repo.search(query=q, content_type=ctype) if (q or ctype) else None
    return render_template(
        "main/catalog.html",
        q=q,
        selected_type=ctype,
        results=results,
        images=repo.list_images(),
        ansible_list=repo.list_ansible(),
        platforms=repo.list_platforms(),
        tools=repo.list_tools(),
    )


@main_bp.route("/support", methods=["GET", "POST"])
@login_required
def support():
    repo = _repo()
    cfg = repo.get_categories_config()
    form = FeedbackForm()
    if form.validate_on_submit():
        # MVP 阶段不落库、不外发，仅提示用户可通过内部工单通道跟进
        flash(
            f"已收到反馈「{form.title.data}」。MVP 阶段暂未对接自动工单系统，如需加急请联系运维值班（详见页面 TODO 通道）。",
            "success",
        )
        return redirect(url_for("main.support"))
    return render_template("main/support.html", faqs=cfg.faqs, form=form)


@main_bp.route("/changelog")
@login_required
def changelog():
    cfg = _repo().get_categories_config()
    return render_template("main/changelog.html", changelog=cfg.changelog)


@main_bp.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@main_bp.route("/readyz")
def readyz():
    repo = _repo()
    if not repo.is_ready():
        return jsonify({"status": "not_ready", "reason": "content repository not loaded"}), 503
    return jsonify({"status": "ready"}), 200
