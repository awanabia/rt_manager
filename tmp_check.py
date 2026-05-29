import sqlite3
from database import DB_PATH

print('DB_PATH=', DB_PATH)
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()
cur.execute('SELECT id, nik, nama_lengkap, no_kk, status_keluarga FROM warga ORDER BY id DESC LIMIT 20')
rows = cur.fetchall()
print('LATEST ROWS:')
for row in rows:
    print(dict(row))
print('\nFamilies with same no_kk:')
cur.execute("SELECT no_kk, count(*) as cnt FROM warga WHERE no_kk IS NOT NULL AND no_kk != '' GROUP BY no_kk HAVING cnt>1")
for row in cur.fetchall():
    print(dict(row))
conn.close()
