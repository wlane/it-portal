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
