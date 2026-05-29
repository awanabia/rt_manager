import os
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'instance', 'rt_manager.db')

os.makedirs(os.path.join(BASE_DIR, 'instance'), exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Tabel warga
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS warga (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nik TEXT UNIQUE NOT NULL,
            nama_lengkap TEXT NOT NULL,
            no_kk TEXT,
            tempat_lahir TEXT,
            tanggal_lahir DATE,
            jenis_kelamin TEXT,
            alamat TEXT,
            no_rt TEXT,
            no_rw TEXT,
            no_hp TEXT,
            status_keluarga TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabel iuran
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS iuran (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            warga_id INTEGER NOT NULL,
            bulan INTEGER NOT NULL,
            tahun INTEGER NOT NULL,
            nominal INTEGER DEFAULT 50000,
            status TEXT DEFAULT 'belum bayar',
            tanggal_bayar DATE,
            keterangan TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (warga_id) REFERENCES warga (id) ON DELETE CASCADE,
            UNIQUE(warga_id, bulan, tahun)
        )
    ''')
    
    # Tabel pengguna
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Insert default admin jika belum ada
    default_admin_password = generate_password_hash('admin')
    cursor.execute('''
        INSERT OR IGNORE INTO users (username, password, role) VALUES ('admin', ?, 'admin')
    ''', (default_admin_password,))

    # Tabel pengaturan iuran
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pengaturan (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert default pengaturan
    cursor.execute('''
        INSERT OR IGNORE INTO pengaturan (key, value) VALUES ('iuran_nominal', '50000')
    ''')
    cursor.execute('''
        INSERT OR IGNORE INTO pengaturan (key, value) VALUES ('login_logo', '')
    ''')
    
    conn.commit()
    conn.close()

def get_iuran_nominal():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM pengaturan WHERE key = 'iuran_nominal'")
    result = cursor.fetchone()
    conn.close()
    return int(result['value']) if result else 50000

def update_iuran_nominal(nominal):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE pengaturan SET value = ?, updated_at = CURRENT_TIMESTAMP 
        WHERE key = 'iuran_nominal'
    ''', (nominal,))
    conn.commit()
    conn.close()


def get_pengaturan_value(key, default=''):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT value FROM pengaturan WHERE key = ?', (key,))
    result = cursor.fetchone()
    conn.close()
    return result['value'] if result else default


def set_pengaturan_value(key, value):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO pengaturan (key, value, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
    ''', (key, value))
    conn.commit()
    conn.close()