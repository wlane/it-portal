from urllib.parse import urlparse

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import HiddenField, PasswordField, StringField
from wtforms.validators import DataRequired

from .providers import AuthProvider, get_current_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


class LoginForm(FlaskForm):
    username = StringField("账号", validators=[DataRequired(message="请输入账号")])
    password = PasswordField("密码", validators=[DataRequired(message="请输入密码")])
    next = HiddenField("next")


def _safe_next_url(target: str | None) -> str:
    default_url = url_for("main.index")
    if not target:
        return default_url
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith("/") or target.startswith("//"):
        return default_url
    return target


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    provider: AuthProvider = current_app.extensions["auth_provider"]
    next_url = _safe_next_url(request.values.get("next"))
    user = get_current_user()
    if user.authenticated:
        return redirect(next_url)

    if not provider.supports_credentials:
        return redirect(provider.login_url(next_url=next_url))

    form = LoginForm(next=next_url)
    if form.validate_on_submit():
        auth_user = provider.authenticate(
            username=form.username.data or "",
            password=form.password.data or "",
        )
        if auth_user is not None:
            provider.save_session_user(auth_user)  # type: ignore[attr-defined]
            flash(f"欢迎回来，{auth_user.display_name}。", "success")
            return redirect(_safe_next_url(form.next.data))
        flash("账号或密码错误，请重试。", "warning")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/callback")
def callback():
    provider: AuthProvider = current_app.extensions["auth_provider"]
    try:
        provider.handle_callback()
    except NotImplementedError as exc:
        flash(str(exc), "warning")
        return redirect(url_for("main.index"))
    return redirect(url_for("main.index"))


@auth_bp.route("/logout", methods=["POST", "GET"])
def logout():
    provider: AuthProvider = current_app.extensions["auth_provider"]
    provider.logout()
    flash("已退出当前会话。", "info")
    if provider.supports_credentials:
        return redirect(url_for("auth.login"))
    return redirect(url_for("main.index"))
