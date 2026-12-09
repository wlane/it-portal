from flask import Blueprint, current_app, flash, redirect, request, url_for

from .providers import AuthProvider, get_current_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login")
def login():
    provider: AuthProvider = current_app.extensions["auth_provider"]
    next_url = request.args.get("next") or url_for("main.index")
    user = get_current_user()
    if user.authenticated:
        return redirect(next_url)
    return redirect(provider.login_url(next_url=next_url))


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
    return redirect(url_for("main.index"))
