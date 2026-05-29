from app import app
import json
from database import get_db

c = app.test_client()

resp = c.get('/api/warga/10')
print('detail status', resp.status_code)
print(resp.data.decode())
