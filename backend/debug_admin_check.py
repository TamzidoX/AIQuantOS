import json
import urllib.request
import traceback

data = json.dumps({'email': 'demo@trading.local', 'password': 'demo1234'}).encode()
req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/login', data=data, headers={'Content-Type': 'application/json'}, method='POST')
resp = urllib.request.urlopen(req)
login = json.loads(resp.read().decode())
token = login['access_token']
req2 = urllib.request.Request('http://127.0.0.1:8000/api/v1/admin/me', headers={'Authorization': f'Bearer {token}'}, method='GET')
try:
    resp2 = urllib.request.urlopen(req2)
    print(resp2.status)
    print(resp2.read().decode())
except Exception as e:
    print(type(e).__name__, e)
    traceback.print_exc()
