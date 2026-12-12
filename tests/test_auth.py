import json
from types import SimpleNamespace
from unittest.mock import MagicMock

from ldap3.core.exceptions import LDAPException
from werkzeug.security import generate_password_hash

from app import create_app
from app.auth.providers import LDAPAuthProvider
from config import TestingConfig


def test_none_auth_mode_allows_direct_access(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "内网研发人员" in resp.get_data(as_text=True)


def test_oidc_auth_mode_redirects_to_login():
    class OIDCConfig(TestingConfig):
        AUTH_MODE = "oidc"

    app = create_app(OIDCConfig)
    client = app.test_client()
    resp = client.get("/images")
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_local_auth_login_and_logout(tmp_path):
    users_file = tmp_path / "users.json"
    users_file.write_text(
        json.dumps(
            {
                "users": [
                    {
                        "username": "alice",
                        "password_hash": generate_password_hash("s3cr3t-pass"),
                        "display_name": "Alice (研发)",
                        "email": "alice@example.invalid",
                        "groups": ["devs"],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    class LocalConfig(TestingConfig):
        AUTH_MODE = "local"
        LOCAL_USERS_FILE = str(users_file)

    app = create_app(LocalConfig)
    client = app.test_client()

    unauth_resp = client.get("/images")
    assert unauth_resp.status_code == 302
    assert "/auth/login" in unauth_resp.headers["Location"]

    bad_resp = client.post(
        "/auth/login",
        data={"username": "alice", "password": "wrong", "next": "/images"},
        follow_redirects=True,
    )
    assert "账号或密码错误" in bad_resp.get_data(as_text=True)

    ok_resp = client.post(
        "/auth/login",
        data={"username": "alice", "password": "s3cr3t-pass", "next": "https://evil.example.com"},
        follow_redirects=False,
    )
    assert ok_resp.status_code == 302
    assert ok_resp.headers["Location"] == "/"

    home_resp = client.get("/images")
    assert home_resp.status_code == 200
    assert "Alice (研发)" in home_resp.get_data(as_text=True)

    logout_resp = client.post("/auth/logout", follow_redirects=False)
    assert logout_resp.status_code == 302
    assert "/auth/login" in logout_resp.headers["Location"]
    assert client.get("/images").status_code == 302


def test_ldap_auth_search_and_bind(monkeypatch):
    class LDAPConfig(TestingConfig):
        AUTH_MODE = "ldap"
        LDAP_SERVER = "ldap.example.invalid"
        LDAP_BASE_DN = "dc=example,dc=invalid"
        LDAP_BIND_DN = "cn=readonly,dc=example,dc=invalid"
        LDAP_BIND_PASSWORD = "bind-secret"

    app = create_app(LDAPConfig)
    provider: LDAPAuthProvider = app.extensions["auth_provider"]

    fake_entry = SimpleNamespace(
        entry_dn="uid=bob,ou=users,dc=example,dc=invalid",
        cn=SimpleNamespace(value="Bob (SRE)"),
        mail=SimpleNamespace(value="bob@example.invalid"),
        memberOf=SimpleNamespace(values=["CN=sre-team,OU=Groups,DC=example,DC=invalid"]),
    )

    def fake_create_conn(user_dn=None, password=None):
        conn = MagicMock()
        if user_dn == "cn=readonly,dc=example,dc=invalid":
            conn.search.return_value = True
            conn.entries = [fake_entry]
            return conn
        if user_dn == "uid=bob,ou=users,dc=example,dc=invalid" and password == "bob-pass":
            return conn
        raise LDAPException("invalid credentials")

    monkeypatch.setattr(provider, "_create_connection", fake_create_conn)

    assert provider.authenticate("bob", "") is None
    assert provider.authenticate("bob", "wrong") is None

    client = app.test_client()
    resp = client.post(
        "/auth/login",
        data={"username": "bob", "password": "bob-pass", "next": "/platforms"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Bob (SRE)" in resp.get_data(as_text=True)


def test_ldap_local_fallback_works_when_enabled(monkeypatch):
    users_json = json.dumps(
        [
            {
                "username": "ops-admin",
                "password_hash": generate_password_hash("fallback-pass"),
                "display_name": "应急管理员",
                "groups": ["ops"],
            }
        ]
    )

    class FallbackConfig(TestingConfig):
        AUTH_MODE = "ldap"
        LDAP_SERVER = "ldap.example.invalid"
        LDAP_BASE_DN = "dc=example,dc=invalid"
        LDAP_ALLOW_LOCAL_FALLBACK = True
        LOCAL_USERS_JSON = users_json

    app = create_app(FallbackConfig)
    provider: LDAPAuthProvider = app.extensions["auth_provider"]

    def failing_ldap(user_dn=None, password=None):
        raise LDAPException("ldap unreachable")

    monkeypatch.setattr(provider, "_create_connection", failing_ldap)

    user = provider.authenticate("ops-admin", "fallback-pass")
    assert user is not None
    assert user.auth_mode == "local"
    assert user.display_name == "应急管理员"
