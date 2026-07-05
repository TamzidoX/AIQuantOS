from fastapi.testclient import TestClient

from trading_platform.presentation.api import create_app


def test_broker_servers_endpoint_returns_catalog() -> None:
    app = create_app()

    with TestClient(app) as client:
        response = client.get("/api/v1/brokers/servers", params={"broker": "MetaTrader 5"})

    assert response.status_code == 200
    data = response.json()
    assert data["broker"] == "metatrader 5"
    assert data["servers"]
    assert any(server["value"] == "MetaQuotes-Demo" for server in data["servers"])
