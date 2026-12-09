from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Callable
from flask import Flask, current_app, g, redirect, request, session, url_for


@dataclass
class UserContext:
    user_id: str
    display_name: str
    email: str = ""
    groups: list[str] = field(default_factory=list)
    authenticated: bool = False
    auth_mode: str = "none"


class AuthProvider(ABC):
    """可插拔认证提供者接口。"""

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


class NoAuthProvider(AuthProvider):
    """内网无认证模式（AUTH_MODE=none），默认直接放行。"""

    def get_current_user(self) -> UserContext:
        return UserContext(
            user_id="internal-dev",
            display_name="内网研发人员",
            email="",
            groups=["internal-developers"],
            authenticated=True,
            auth_mode="none",
        )

    def login_url(self, next_url: str = "/") -> str:
        return next_url

    def handle_callback(self) -> UserContext:
        return self.get_current_user()

    def logout(self) -> None:
        session.clear()


class OIDCAuthProvider(AuthProvider):
    """OIDC/SSO 认证骨架（AUTH_MODE=oidc 时启用，MVP 阶段仅预留扩展点）。"""

    def __init__(self, issuer: str, client_id: str, client_secret: str, redirect_uri: str) -> None:
        self.issuer = issuer
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def get_current_user(self) -> UserContext:
        user_data = session.get("oidc_user")
        if user_data:
            return UserContext(
                user_id=user_data.get("sub", "unknown"),
                display_name=user_data.get("name", "SSO 用户"),
                email=user_data.get("email", ""),
                groups=user_data.get("groups", []),
                authenticated=True,
                auth_mode="oidc",
            )
        return UserContext(
            user_id="anonymous",
            display_name="未登录访客",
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
    if mode == "oidc":
        return OIDCAuthProvider(
            issuer=app.config.get("OIDC_ISSUER", ""),
            client_id=app.config.get("OIDC_CLIENT_ID", ""),
            client_secret=app.config.get("OIDC_CLIENT_SECRET", ""),
            redirect_uri=app.config.get("OIDC_REDIRECT_URI", ""),
        )
    return NoAuthProvider()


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
