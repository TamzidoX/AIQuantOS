"""Tests for the internal MT5 gateway endpoints."""

from fastapi.testclient import TestClient

from trading_platform.infrastructure.mt5 import MT5SessionInfo, MT5TerminalStatus
from trading_platform.presentation.api import create_app


class FakeMT5Manager:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []

    async def connect_account_local(self, account_id: str, server: str, login: str, password: str) -> MT5SessionInfo:
        self.calls.append(("connect", {"account_id": account_id, "server": server, "login": login, "password": password}))
        return MT5SessionInfo(
            account_id=account_id,
            account_number=login,
            broker_server=server,
            login_time="2024-01-01T00:00:00Z",
            connection_status=MT5TerminalStatus.CONNECTED,
            trade_allowed=True,
            balance=10000.0,
            equity=10000.0,
            margin=0.0,
            free_margin=10000.0,
            pnl=0.0,
            leverage=100,
            tradable_pairs=["EURUSD"],
            terminal_info={"mode": "local"},
        )


def test_internal_mt5_gateway_accepts_server_side_login() -> None:
    app = create_app()
    fake_manager = FakeMT5Manager()
    app.state.container.register("mt5_manager", fake_manager)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/mt5/gateway/sessions",
            json={
                "account_id": "acct-1",
                "server": "Broker-Server",
                "login": "123456",
                "password": "secret123",
            },
        )

    assert response.status_code == 200
    assert response.json()["account_number"] == "123456"
    assert response.json()["broker_server"] == "Broker-Server"
    assert fake_manager.calls[0][0] == "connect"
