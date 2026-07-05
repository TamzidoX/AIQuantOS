import json
import urllib.request

for port in [8000, 8001]:
    try:
        login_req = urllib.request.Request(
            f'http://127.0.0.1:{port}/api/v1/auth/login',
            data=json.dumps({'email':'admin@trading.local','password':'admin1234'}).encode(),
            headers={'Content-Type':'application/json'},
            method='POST',
        )
        with urllib.request.urlopen(login_req, timeout=10) as resp:
            data = json.load(resp)
            token = data.get('access_token')
            print(f'PORT {port} LOGIN {resp.status}')
            if token:
                headers = {'Authorization': f'Bearer {token}', 'Content-Type':'application/json'}
                get_req = urllib.request.Request(f'http://127.0.0.1:{port}/api/v1/admin/site-settings', headers=headers, method='GET')
                with urllib.request.urlopen(get_req, timeout=10) as get_resp:
                    print(f'PORT {port} GET {get_resp.status} {get_resp.read().decode()}')
                put_payload = json.dumps({'site_title':'Test Title','site_logo_url':'','footer_text':'Test Footer','footer_link_url':''}).encode()
                put_req = urllib.request.Request(f'http://127.0.0.1:{port}/api/v1/admin/site-settings', data=put_payload, headers=headers, method='PUT')
                with urllib.request.urlopen(put_req, timeout=10) as put_resp:
                    print(f'PORT {port} PUT {put_resp.status} {put_resp.read().decode()}')
    except Exception as exc:
        print(f'PORT {port} ERROR {exc}')
