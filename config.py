import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-in-production")
    CONTENT_DIR = Path(os.environ.get("CONTENT_DIR", BASE_DIR / "content"))

    # 认证模式: none | oidc (预留)
    AUTH_MODE = os.environ.get("AUTH_MODE", "none").lower()
    OIDC_ISSUER = os.environ.get("OIDC_ISSUER", "")
    OIDC_CLIENT_ID = os.environ.get("OIDC_CLIENT_ID", "")
    OIDC_CLIENT_SECRET = os.environ.get("OIDC_CLIENT_SECRET", "")
    OIDC_REDIRECT_URI = os.environ.get("OIDC_REDIRECT_URI", "")

    # 安全与 Cookie 配置
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 限制上传文件最大 2MB
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"

    PORTAL_TITLE = os.environ.get("PORTAL_TITLE", "运维服务门户")
    PORTAL_ENV = os.environ.get("PORTAL_ENV", "internal")


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    AUTH_MODE = "none"
