def test_core_pages_return_200(client):
    for path in ["/", "/catalog", "/images", "/ansible", "/platforms", "/tools", "/support", "/changelog"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} returned {resp.status_code}"


def test_detail_pages_return_200(client):
    for path in [
        "/images/nginx-base",
        "/ansible/cleanup-stale-pv",
        "/platforms/openshift",
        "/platforms/sks",
        "/platforms/aks",
        "/tools/harbor",
    ]:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} returned {resp.status_code}"


def test_destructive_ansible_shows_warning(client):
    resp = client.get("/ansible/cleanup-stale-pv")
    html = resp.get_data(as_text=True)
    assert "高危脚本警告" in html


def test_platform_comparison_table_present(client):
    resp = client.get("/platforms")
    html = resp.get_data(as_text=True)
    assert "平台能力横向对比表" in html
    assert "OpenShift" in html
    assert "SKS" in html
    assert "AKS" in html


def test_health_and_ready_endpoints(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_404_page(client):
    resp = client.get("/images/non-existent-id")
    assert resp.status_code == 404
    assert "404" in resp.get_data(as_text=True)


def test_security_headers_present(client):
    resp = client.get("/")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert "Content-Security-Policy" in resp.headers
