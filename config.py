import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-in-production")
    CONTENT_DIR = Path(os.environ.get("CONTENT_DIR", BASE_DIR / "content"))

    # 认证模式: none | local | ldap | oidc
    AUTH_MODE = os.environ.get("AUTH_MODE", "none").lower()
    NONE_AUTH_ROLE = os.environ.get("NONE_AUTH_ROLE", "admin").lower()
    ADMIN_USERS = [u.strip() for u in os.environ.get("ADMIN_USERS", "").split(",") if u.strip()]
    ADMIN_GROUPS = [g.strip() for g in os.environ.get("ADMIN_GROUPS", "").split(",") if g.strip()]
    OIDC_ISSUER = os.environ.get("OIDC_ISSUER", "")
    OIDC_CLIENT_ID = os.environ.get("OIDC_CLIENT_ID", "")
    OIDC_CLIENT_SECRET = os.environ.get("OIDC_CLIENT_SECRET", "")
    OIDC_REDIRECT_URI = os.environ.get("OIDC_REDIRECT_URI", "")

    # 本地账号认证配置（AUTH_MODE=local 时使用，密码仅存哈希，不存明文）
    LOCAL_USERS_FILE = os.environ.get("LOCAL_USERS_FILE", "")
    LOCAL_USERS_JSON = os.environ.get("LOCAL_USERS_JSON", "")

    # LDAP/AD 认证配置（AUTH_MODE=ldap 时使用）
    LDAP_SERVER = os.environ.get("LDAP_SERVER", "")
    LDAP_PORT = int(os.environ.get("LDAP_PORT", "389"))
    LDAP_USE_SSL = os.environ.get("LDAP_USE_SSL", "false").lower() == "true"
    LDAP_START_TLS = os.environ.get("LDAP_START_TLS", "false").lower() == "true"
    LDAP_BASE_DN = os.environ.get("LDAP_BASE_DN", "")
    LDAP_USER_DN_TEMPLATE = os.environ.get("LDAP_USER_DN_TEMPLATE", "")
    LDAP_BIND_DN = os.environ.get("LDAP_BIND_DN", "")
    LDAP_BIND_PASSWORD = os.environ.get("LDAP_BIND_PASSWORD", "")
    LDAP_USER_FILTER = os.environ.get("LDAP_USER_FILTER", "(uid={username})")
    LDAP_ATTR_NAME = os.environ.get("LDAP_ATTR_NAME", "cn")
    LDAP_ATTR_EMAIL = os.environ.get("LDAP_ATTR_EMAIL", "mail")
    LDAP_ATTR_GROUPS = os.environ.get("LDAP_ATTR_GROUPS", "memberOf")
    LDAP_TIMEOUT = int(os.environ.get("LDAP_TIMEOUT", "5"))
    LDAP_ALLOW_LOCAL_FALLBACK = os.environ.get("LDAP_ALLOW_LOCAL_FALLBACK", "false").lower() == "true"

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
