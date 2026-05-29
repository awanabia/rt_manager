from app import app
import json

c = app.test_client()
login_resp = c.post('/login', data={'username': 'admin', 'password': 'admin'}, follow_redirects=True)
print('login', login_resp.status_code)
resp = c.get('/api/warga/10')
print('detail status', resp.status_code)
print(resp.data.decode())
