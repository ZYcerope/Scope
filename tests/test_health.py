from fastapi.testclient import TestClient

from nailscope.main import app

client = TestClient(app)


def test_liveness_endpoint_is_available() -> None:
    response = client.get("/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_capabilities_do_not_claim_diagnosis() -> None:
    response = client.get("/v1/capabilities")
    assert response.status_code == 200
    payload = response.json()
    assert payload["disease_diagnosis"] is False
    assert payload["treatment_recommendations"] is False
    assert payload["raw_image_retention"] is False
