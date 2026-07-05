from fastapi.testclient import TestClient

from trading_platform.core.config import get_settings
from trading_platform.core.container import Container
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.repositories.audit_log_repository_sql import SqlAuditLogRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.presentation.api import create_app


def test_mt5_websocket_emits_live_account_snapshot() -> None:
    app = create_app()
    test_container = Container()
    test_container.register("settings", get_settings())
    test_container.register("event_bus", InMemoryEventBus())
    test_container.register("audit_log_repo_factory", lambda session: SqlAuditLogRepository(session))
    test_container.register("user_repo_factory", lambda session: SqlUserRepository(session))
    app.state.container = test_container

    with TestClient(app) as client:
        with client.websocket_connect("/ws/brokers/demo-account") as websocket:
            websocket.send_json(
                {
                    "type": "connect",
                    "broker": "mt5",
                    "server": "MetaQuotes-Demo",
                    "login": "100123",
                    "password": "secret",
                }
            )
            message = websocket.receive_json()

    assert message["connected"] is True
    assert message["broker"] == "mt5"
    assert message["account"]["balance"] >= 0
    assert message["tradable_pairs"]
