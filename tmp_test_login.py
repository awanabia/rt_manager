from app import app
import json
from database import get_db

c = app.test_client()

login_resp = c.post('/login', data={'username': 'admin', 'password': 'admin'}, follow_redirects=True)
print('login', login_resp.status_code)
print(login_resp.data.decode()[:200])

data = {
    "nik": "9999000011112222",
    "nama_lengkap": "Payload Test Head",
    "no_kk": "8888777766665555",
    "tempat_lahir": "Jakarta",
    "tanggal_lahir": "1970-01-01",
    "jenis_kelamin": "Laki-laki",
    "alamat": "Jl Test",
    "no_rt": "01",
    "no_rw": "02",
    "no_hp": "081234567890",
    "status_keluarga": "Kepala Keluarga",
    "members": [
        {
            "nik": "9999000011113333",
            "nama_lengkap": "Payload Test Istri",
            "status_keluarga": "Istri",
            "jenis_kelamin": "Perempuan",
            "tanggal_lahir": "1975-02-02",
            "no_hp": "081098765432"
        }
    ]
}

resp = c.post('/api/warga', data=json.dumps(data), content_type='application/json')
print('post status', resp.status_code, resp.data.decode())

conn = get_db()
cur = conn.cursor()
cur.execute('SELECT id, nik, nama_lengkap, no_kk, status_keluarga FROM warga WHERE no_kk=? ORDER BY id', (data['no_kk'],))
rows = [dict(r) for r in cur.fetchall()]
print('rows for no_kk', data['no_kk'], rows)
conn.close()
