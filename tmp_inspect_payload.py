import os, json
from database import get_db

p = os.path.join(os.path.dirname(__file__), 'instance', 'last_warga_payload.json')
if not os.path.exists(p):
    print('NO_PAYLOAD_FILE')
    exit(1)

data = json.load(open(p, 'r', encoding='utf-8'))
print('PAYLOAD:', json.dumps(data, ensure_ascii=False, indent=2))
no_kk = (data.get('no_kk') or '').strip()
print('\nEXTRACTED no_kk:', no_kk)
conn = get_db()
cur = conn.cursor()
cur.execute('SELECT id, nik, nama_lengkap, status_keluarga FROM warga WHERE no_kk=? ORDER BY id', (no_kk,))
rows = [dict(r) for r in cur.fetchall()]
print('\nDB ROWS FOR no_kk:', rows)
conn.close()
