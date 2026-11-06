from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_system_stats_reports_host_usage():
    response = client.get("/api/v1/system/stats")

    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["cpu_percent"] <= 100
    assert body["cpu_cores"] >= 1
    for key in ("memory", "disk"):
        assert 0 < body[key]["used_bytes"] <= body[key]["total_bytes"]
        assert 0 <= body[key]["percent"] <= 100
    assert "gpu" in body  # None on a host with no readable GPU
    assert body["uptime_seconds"] > 0
