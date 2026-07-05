from trading_platform.presentation.api import create_app
from fastapi.testclient import TestClient

app = create_app()
with TestClient(app) as client:
    with client.websocket_connect('/ws/brokers/1100501238') as websocket:
        websocket.send_json({
            'type': 'connect',
            'broker': 'mt5',
            'server': 'JustMarkets-Demo2',
            'login': '1100501238',
            'password': '3800T@mzed',
        })
        print(websocket.receive_json())
