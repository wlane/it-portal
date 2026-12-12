import sys
from flask import Flask, g, render_template
from flask_wtf.csrf import CSRFProtect

from config import Config
from .auth import auth_bp, auth_cli, build_auth_provider
from .auth.providers import get_current_user
from .blueprints import ansible_bp, api_bp, images_bp, main_bp, platforms_bp, tools_bp
from .content_engine import FileContentRepository
from .content_engine.cli import content_cli

csrf = CSRFProtect()


def create_app(config_object: type[Config] | object | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    # Jinja2 默认对 .html 开启 autoescape，此处显式确认
    app.jinja_options = {**app.jinja_options, "autoescape": True}

    csrf.init_app(app)

    # 注册可插拔内容仓库
    repo = FileContentRepository(app.config["CONTENT_DIR"])
    is_validate_cli = len(sys.argv) >= 3 and sys.argv[1] == "content" and sys.argv[2] == "validate"
    if not is_validate_cli:
        repo.reload()
    app.extensions["content_repo"] = repo

    # 注册可插拔认证提供者
    app.extensions["auth_provider"] = build_auth_provider(app)

    # 注册 CLI 命令
    app.cli.add_command(content_cli)
    app.cli.add_command(auth_cli)

    # 注册 Blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(images_bp)
    app.register_blueprint(ansible_bp)
    app.register_blueprint(platforms_bp)
    app.register_blueprint(tools_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)

    @app.before_request
    def load_user_context() -> None:
        g.user = get_current_user()

    @app.context_processor
    def inject_globals() -> dict[str, object]:
        return {
            "portal_title": app.config.get("PORTAL_TITLE", "运维服务门户"),
            "portal_env": app.config.get("PORTAL_ENV", "internal"),
            "current_user": get_current_user(),
            "auth_mode": app.config.get("AUTH_MODE", "none"),
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self';",
        )
        return response

    @app.errorhandler(403)
    def handle_403(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_404(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_500(error):
        return render_template("errors/500.html"), 500

    return app
