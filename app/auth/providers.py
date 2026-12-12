from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import wraps
import json
from pathlib import Path
from typing import Any, Callable

from flask import Flask, abort, current_app, g, redirect, request, session, url_for
from ldap3 import ALL, Connection, Server
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars
from ldap3.utils.dn import escape_rdn
from werkzeug.security import check_password_hash


@dataclass
class UserContext:
    user_id: str
    display_name: str
    email: str = ""
    groups: list[str] = field(default_factory=list)
    role: str = "user"  # admin | user
    authenticated: bool = False
    auth_mode: str = "none"

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


def resolve_role(
    username: str,
    groups: list[str],
    explicit_role: str | None = None,
    admin_users: list[str] | None = None,
    admin_groups: list[str] | None = None,
) -> str:
    """根据显式角色、管理员用户名单与管理员组名单计算最终角色（admin 或 user）。"""
    if explicit_role and explicit_role.strip().lower() == "admin":
        return "admin"
    if admin_users and username in admin_users:
        return "admin"
    if admin_groups and any(g_name in admin_groups for g_name in groups):
        return "admin"
    return "user"


class AuthProvider(ABC):
    """可插拔认证提供者接口。"""

    supports_credentials: bool = False

    @abstractmethod
    def get_current_user(self) -> UserContext:
        ...

    @abstractmethod
    def login_url(self, next_url: str = "/") -> str:
        ...

    @abstractmethod
    def handle_callback(self) -> UserContext:
        ...

    @abstractmethod
    def logout(self) -> None:
        ...

    def authenticate(self, username: str, password: str) -> UserContext | None:
        return None


class _SessionAuthMixin:
    """基于 Flask Session 存储登录态的公共逻辑（用于 local / ldap 模式）。"""

    session_key = "auth_user"
    mode_name = "local"

    def get_current_user(self) -> UserContext:
        data = session.get(self.session_key)
        if isinstance(data, dict) and data.get("user_id"):
            return UserContext(
                user_id=data["user_id"],
                display_name=data.get("display_name") or data["user_id"],
                email=data.get("email", ""),
                groups=list(data.get("groups", [])),
                role=data.get("role", "user"),
                authenticated=True,
                auth_mode=data.get("auth_mode", self.mode_name),
            )
        return UserContext(
            user_id="anonymous",
            display_name="未登录访客",
            role="user",
            authenticated=False,
            auth_mode=self.mode_name,
        )

    def save_session_user(self, user: UserContext) -> None:
        session[self.session_key] = {
            "user_id": user.user_id,
            "display_name": user.display_name,
            "email": user.email,
            "groups": user.groups,
            "role": user.role,
            "auth_mode": user.auth_mode,
        }

    def login_url(self, next_url: str = "/") -> str:
        return url_for("auth.login", next=next_url)

    def handle_callback(self) -> UserContext:
        return self.get_current_user()

    def logout(self) -> None:
        session.pop(self.session_key, None)


class NoAuthProvider(AuthProvider):
    """内网无认证模式（AUTH_MODE=none），默认直接放行。"""

    def __init__(self, default_role: str = "admin") -> None:
        self.default_role = "admin" if default_role == "admin" else "user"

    def get_current_user(self) -> UserContext:
        return UserContext(
            user_id="internal-dev",
            display_name="内网研发人员",
            email="",
            groups=["internal-developers"],
            role=self.default_role,
            authenticated=True,
            auth_mode="none",
        )

    def login_url(self, next_url: str = "/") -> str:
        return next_url

    def handle_callback(self) -> UserContext:
        return self.get_current_user()

    def logout(self) -> None:
        session.clear()


class LocalAuthProvider(_SessionAuthMixin, AuthProvider):
    """本地普通账号认证模式（AUTH_MODE=local），密码仅以哈希形式读取。"""

    supports_credentials = True
    mode_name = "local"

    def __init__(
        self,
        users_file: str = "",
        users_json: str = "",
        admin_users: list[str] | None = None,
        admin_groups: list[str] | None = None,
    ) -> None:
        self.users_file = users_file
        self.users_json = users_json
        self.admin_users = admin_users or []
        self.admin_groups = admin_groups or []

    def _load_users(self) -> dict[str, dict[str, Any]]:
        raw_data: Any = None
        if self.users_file:
            path = Path(self.users_file)
            if path.exists():
                raw_data = json.loads(path.read_text(encoding="utf-8"))
        elif self.users_json:
            raw_data = json.loads(self.users_json)

        if not raw_data:
            return {}

        records = raw_data.get("users", []) if isinstance(raw_data, dict) else raw_data
        users: dict[str, dict[str, Any]] = {}
        for rec in records:
            if isinstance(rec, dict) and rec.get("username") and rec.get("password_hash"):
                users[str(rec["username"]).strip()] = rec
        return users

    def authenticate(self, username: str, password: str) -> UserContext | None:
        uname = (username or "").strip()
        if not uname or not password:
            return None

        users = self._load_users()
        record = users.get(uname)
        if not record:
            return None

        if not check_password_hash(record["password_hash"], password):
            return None

        groups = list(record.get("groups", []))
        role = resolve_role(
            username=uname,
            groups=groups,
            explicit_role=record.get("role"),
            admin_users=self.admin_users,
            admin_groups=self.admin_groups,
        )

        return UserContext(
            user_id=uname,
            display_name=record.get("display_name") or uname,
            email=record.get("email", ""),
            groups=groups,
            role=role,
            authenticated=True,
            auth_mode="local",
        )


class LDAPAuthProvider(_SessionAuthMixin, AuthProvider):
    """LDAP / Active Directory 认证模式（AUTH_MODE=ldap）。"""

    supports_credentials = True
    mode_name = "ldap"

    def __init__(
        self,
        server_host: str,
        port: int = 389,
        use_ssl: bool = False,
        start_tls: bool = False,
        base_dn: str = "",
        user_dn_template: str = "",
        bind_dn: str = "",
        bind_password: str = "",
        user_filter: str = "(uid={username})",
        attr_name: str = "cn",
        attr_email: str = "mail",
        attr_groups: str = "memberOf",
        timeout: int = 5,
        local_fallback: LocalAuthProvider | None = None,
        admin_users: list[str] | None = None,
        admin_groups: list[str] | None = None,
    ) -> None:
        self.server_host = server_host
        self.port = port
        self.use_ssl = use_ssl
        self.start_tls = start_tls
        self.base_dn = base_dn
        self.user_dn_template = user_dn_template
        self.bind_dn = bind_dn
        self.bind_password = bind_password
        self.user_filter = user_filter
        self.attr_name = attr_name
        self.attr_email = attr_email
        self.attr_groups = attr_groups
        self.timeout = timeout
        self.local_fallback = local_fallback
        self.admin_users = admin_users or []
        self.admin_groups = admin_groups or []

    def _create_connection(self, user_dn: str | None = None, password: str | None = None) -> Connection:
        server = Server(
            self.server_host,
            port=self.port,
            use_ssl=self.use_ssl,
            get_info=ALL,
            connect_timeout=self.timeout,
        )
        conn = Connection(
            server,
            user=user_dn,
            password=password,
            auto_bind=False,
            receive_timeout=self.timeout,
        )
        conn.open()
        if self.start_tls and not self.use_ssl:
            conn.start_tls()
        if not conn.bind():
            conn.unbind()
            raise LDAPException(f"LDAP bind failed: {conn.result}")
        return conn

    @staticmethod
    def _extract_attr(entry: Any, attr_name: str) -> str:
        if not attr_name or not hasattr(entry, attr_name):
            return ""
        val = getattr(entry, attr_name).value
        if isinstance(val, list):
            return str(val[0]) if val else ""
        return str(val) if val else ""

    @staticmethod
    def _extract_groups(entry: Any, attr_name: str) -> list[str]:
        if not attr_name or not hasattr(entry, attr_name):
            return []
        raw = getattr(entry, attr_name).values
        groups: list[str] = []
        for g_item in raw:
            text = str(g_item)
            if text.upper().startswith("CN="):
                cn_part = text.split(",", 1)[0][3:].strip()
                if cn_part:
                    groups.append(cn_part)
            elif text.strip():
                groups.append(text.strip())
        return groups

    def _authenticate_ldap(self, username: str, password: str) -> UserContext | None:
        if not self.server_host:
            return None

        attrs = [a for a in {self.attr_name, self.attr_email, self.attr_groups} if a]
        user_dn = ""
        display_name = username
        email = ""
        groups: list[str] = []

        if self.user_dn_template:
            safe_rdn = escape_rdn(username)
            user_dn = self.user_dn_template.format(username=safe_rdn)
            conn: Connection | None = None
            try:
                conn = self._create_connection(user_dn=user_dn, password=password)
                if self.base_dn and attrs:
                    search_filter = self.user_filter.format(username=escape_filter_chars(username))
                    if conn.search(self.base_dn, search_filter, attributes=attrs) and conn.entries:
                        entry = conn.entries[0]
                        display_name = self._extract_attr(entry, self.attr_name) or username
                        email = self._extract_attr(entry, self.attr_email)
                        groups = self._extract_groups(entry, self.attr_groups)
            except LDAPException:
                return None
            finally:
                if conn is not None:
                    try:
                        conn.unbind()
                    except Exception:
                        pass

            role = resolve_role(
                username=username,
                groups=groups,
                admin_users=self.admin_users,
                admin_groups=self.admin_groups,
            )
            return UserContext(
                user_id=username,
                display_name=display_name,
                email=email,
                groups=groups,
                role=role,
                authenticated=True,
                auth_mode="ldap",
            )

        if not self.base_dn:
            return None

        search_conn: Connection | None = None
        try:
            search_conn = self._create_connection(
                user_dn=self.bind_dn or None,
                password=self.bind_password or None,
            )
            search_filter = self.user_filter.format(username=escape_filter_chars(username))
            found = search_conn.search(self.base_dn, search_filter, attributes=attrs)
            if not found or not search_conn.entries:
                return None
            entry = search_conn.entries[0]
            user_dn = str(entry.entry_dn)
            display_name = self._extract_attr(entry, self.attr_name) or username
            email = self._extract_attr(entry, self.attr_email)
            groups = self._extract_groups(entry, self.attr_groups)
        except LDAPException:
            return None
        finally:
            if search_conn is not None:
                try:
                    search_conn.unbind()
                except Exception:
                    pass

        user_conn: Connection | None = None
        try:
            user_conn = self._create_connection(user_dn=user_dn, password=password)
        except LDAPException:
            return None
        finally:
            if user_conn is not None:
                try:
                    user_conn.unbind()
                except Exception:
                    pass

        role = resolve_role(
            username=username,
            groups=groups,
            admin_users=self.admin_users,
            admin_groups=self.admin_groups,
        )
        return UserContext(
            user_id=username,
            display_name=display_name,
            email=email,
            groups=groups,
            role=role,
            authenticated=True,
            auth_mode="ldap",
        )

    def authenticate(self, username: str, password: str) -> UserContext | None:
        uname = (username or "").strip()
        if not uname or not password:
            return None

        user = self._authenticate_ldap(uname, password)
        if user is not None:
            return user

        if self.local_fallback is not None:
            return self.local_fallback.authenticate(uname, password)

        return None


class OIDCAuthProvider(AuthProvider):
    """OIDC/SSO 认证骨架（AUTH_MODE=oidc 时启用，MVP 阶段仅预留扩展点）。"""

    def __init__(
        self,
        issuer: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
        admin_users: list[str] | None = None,
        admin_groups: list[str] | None = None,
    ) -> None:
        self.issuer = issuer
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.admin_users = admin_users or []
        self.admin_groups = admin_groups or []

    def get_current_user(self) -> UserContext:
        user_data = session.get("oidc_user")
        if user_data:
            uname = user_data.get("sub", "unknown")
            groups = user_data.get("groups", [])
            role = resolve_role(
                username=uname,
                groups=groups,
                explicit_role=user_data.get("role"),
                admin_users=self.admin_users,
                admin_groups=self.admin_groups,
            )
            return UserContext(
                user_id=uname,
                display_name=user_data.get("name", "SSO 用户"),
                email=user_data.get("email", ""),
                groups=groups,
                role=role,
                authenticated=True,
                auth_mode="oidc",
            )
        return UserContext(
            user_id="anonymous",
            display_name="未登录访客",
            role="user",
            authenticated=False,
            auth_mode="oidc",
        )

    def login_url(self, next_url: str = "/") -> str:
        # TODO: 接入真实 OIDC 库（如 Authlib）后，生成带 state/nonce 的授权跳转地址
        session["auth_next"] = next_url
        return url_for("auth.callback")

    def handle_callback(self) -> UserContext:
        # TODO: 使用 OIDC_ISSUER / OIDC_CLIENT_ID / OIDC_CLIENT_SECRET 交换 Token 并解析 ID Token
        raise NotImplementedError("OIDC 回调尚未接入真实 IdP，请先在配置中接入 OIDC 客户端")

    def logout(self) -> None:
        session.pop("oidc_user", None)


def build_auth_provider(app: Flask) -> AuthProvider:
    mode = app.config.get("AUTH_MODE", "none").lower()
    admin_users = list(app.config.get("ADMIN_USERS", []))
    admin_groups = list(app.config.get("ADMIN_GROUPS", []))

    if mode == "oidc":
        return OIDCAuthProvider(
            issuer=app.config.get("OIDC_ISSUER", ""),
            client_id=app.config.get("OIDC_CLIENT_ID", ""),
            client_secret=app.config.get("OIDC_CLIENT_SECRET", ""),
            redirect_uri=app.config.get("OIDC_REDIRECT_URI", ""),
            admin_users=admin_users,
            admin_groups=admin_groups,
        )
    if mode == "local":
        return LocalAuthProvider(
            users_file=app.config.get("LOCAL_USERS_FILE", ""),
            users_json=app.config.get("LOCAL_USERS_JSON", ""),
            admin_users=admin_users,
            admin_groups=admin_groups,
        )
    if mode == "ldap":
        fallback = None
        if app.config.get("LDAP_ALLOW_LOCAL_FALLBACK", False):
            fallback = LocalAuthProvider(
                users_file=app.config.get("LOCAL_USERS_FILE", ""),
                users_json=app.config.get("LOCAL_USERS_JSON", ""),
                admin_users=admin_users,
                admin_groups=admin_groups,
            )
        return LDAPAuthProvider(
            server_host=app.config.get("LDAP_SERVER", ""),
            port=int(app.config.get("LDAP_PORT", 389)),
            use_ssl=bool(app.config.get("LDAP_USE_SSL", False)),
            start_tls=bool(app.config.get("LDAP_START_TLS", False)),
            base_dn=app.config.get("LDAP_BASE_DN", ""),
            user_dn_template=app.config.get("LDAP_USER_DN_TEMPLATE", ""),
            bind_dn=app.config.get("LDAP_BIND_DN", ""),
            bind_password=app.config.get("LDAP_BIND_PASSWORD", ""),
            user_filter=app.config.get("LDAP_USER_FILTER", "(uid={username})"),
            attr_name=app.config.get("LDAP_ATTR_NAME", "cn"),
            attr_email=app.config.get("LDAP_ATTR_EMAIL", "mail"),
            attr_groups=app.config.get("LDAP_ATTR_GROUPS", "memberOf"),
            timeout=int(app.config.get("LDAP_TIMEOUT", 5)),
            local_fallback=fallback,
            admin_users=admin_users,
            admin_groups=admin_groups,
        )
    return NoAuthProvider(default_role=app.config.get("NONE_AUTH_ROLE", "admin"))


def get_current_user() -> UserContext:
    user = getattr(g, "user", None)
    if user is None:
        provider: AuthProvider = current_app.extensions["auth_provider"]
        user = provider.get_current_user()
        g.user = user
    return user


class _CurrentUserProxy:
    def __getattr__(self, name: str) -> Any:
        return getattr(get_current_user(), name)


current_user = _CurrentUserProxy()


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user = get_current_user()
        if not user.authenticated:
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user = get_current_user()
        if not user.authenticated:
            return redirect(url_for("auth.login", next=request.full_path))
        if not user.is_admin:
            abort(403)
        return view(*args, **kwargs)

    return wrapped
