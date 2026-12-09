from app import create_app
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
