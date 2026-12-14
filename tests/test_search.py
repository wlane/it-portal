import pytest


def test_search_limit_preserves_order_and_total(client):
    full = client.get("/api/search").get_json()
    limited = client.get("/api/search?limit=2").get_json()
    assert limited["items"] == full["items"][:2]
    assert limited["count"] == len(full["items"]) > 2
    for value in ("0", "-1", "abc"):
        assert client.get(f"/api/search?limit={value}").status_code == 400


def test_invalid_type_is_not_a_global_search(client):
    resp = client.get("/api/search?type=typo")
    assert resp.status_code == 400
    assert "type" in resp.get_json()["error"]
    assert client.get("/catalog?type=typo").status_code == 400


@pytest.mark.parametrize("query,expected_type", [
    ("platform=SKS", "images"),
    ("arch=linux/arm64", "images"),
    ("risk_level=destructive", "ansible"),
    ("target_env=prod", "ansible"),
    ("category=registry", "tools"),
])
def test_api_filters_only_applicable_types(client, query, expected_type):
    data = client.get(f"/api/search?{query}").get_json()
    assert {item["type"] for item in data["items"]} == {expected_type}


def test_api_incompatible_filters_return_no_matches(client):
    for query in ("platform=SKS&category=registry", "type=tools&platform=SKS"):
        data = client.get(f"/api/search?{query}").get_json()
        assert data["count"] == 0 and data["items"] == []


def test_api_search_returns_matches(client):
    resp = client.get("/api/search?q=nginx")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] >= 1
    assert any(item["id"] == "nginx-base" for item in data["items"])


def test_images_combined_filters(client):
    resp = client.get("/images?platform=OpenShift&arch=linux/arm64&status=active")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "nginx-base" in html
    assert "node-20-alpine" not in html


def test_ansible_risk_filter(client):
    resp = client.get("/ansible?risk_level=destructive")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "cleanup-stale-pv" in html
    assert "check-cluster-health" not in html
