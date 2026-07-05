from fastapi.testclient import TestClient

from trading_platform.presentation.api import create_app


def test_mt5_websocket_rejects_invalid_server_or_login() -> None:
    app = create_app()

    with TestClient(app) as client:
        with client.websocket_connect("/ws/brokers/any-account") as websocket:
            websocket.send_json(
                {
                    "type": "connect",
                    "broker": "mt5",
                    "server": "invalid_server!",
                    "login": "abc123",
                    "password": "123",
                }
            )
            message = websocket.receive_json()

    assert message["connected"] is False
    assert message["status"] == "authentication_failed"
    assert "Invalid MT5 server name format" in message["message"] or "MT5 login must be a numeric account number" in message["message"]
