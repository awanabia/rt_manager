import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session, g
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from database import init_db, get_db, get_iuran_nominal, update_iuran_nominal, get_pengaturan_value, set_pengaturan_value
from datetime import datetime
import sqlite3

app = Flask(__name__)
app.secret_key = 'rt_manager_secret_key_2024'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
ALLOWED_LOGO_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

# Inisialisasi database
init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_LOGO_EXTENSIONS


def get_login_logo_url():
    logo_path = get_pengaturan_value('login_logo', '').strip()
    if logo_path:
        return url_for('static', filename=logo_path)
    return None


@app.before_request
def load_user():
    g.user = None
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, role FROM users WHERE id = ?', (session['user_id'],))
        row = cursor.fetchone()
        conn.close()
        if row:
            g.user = dict(row)

@app.before_request
def require_login():
    if request.endpoint in ('login', 'logout', 'static'):
        return
    if 'user_id' not in session:
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        return redirect(url_for('login'))

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('user_role') != 'admin':
            if request.path.startswith('/api/'):
                return jsonify({'success': False, 'error': 'Forbidden'}), 403
            flash('Akses ditolak. Hanya admin yang dapat mengakses halaman ini.')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['user_role'] = user['role']
            return redirect(url_for('index'))
        return render_template('login.html', error='Username atau password salah', logo_url=get_login_logo_url())
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('login.html', logo_url=get_login_logo_url())

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/users')
@admin_required
def users():
    return render_template('users.html')

@app.route('/admin/logo', methods=['GET', 'POST'])
@admin_required
def admin_logo():
    logo_url = get_login_logo_url()
    if request.method == 'POST':
        if 'logo' not in request.files:
            flash('File logo tidak ditemukan.')
            return redirect(url_for('admin_logo'))
        file = request.files['logo']
        if file.filename == '':
            flash('Silakan pilih file logo.')
            return redirect(url_for('admin_logo'))
        if not allowed_file(file.filename):
            flash('Format file tidak didukung. Gunakan PNG, JPG, JPEG, GIF, atau WEBP.')
            return redirect(url_for('admin_logo'))

        filename = secure_filename(file.filename)
        _, ext = os.path.splitext(filename)
        saved_filename = f'login-logo{ext.lower()}'
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], saved_filename)
        file.save(file_path)
        set_pengaturan_value('login_logo', f'uploads/{saved_filename}')
        flash('Logo berhasil diperbarui.')
        return redirect(url_for('admin_logo'))

    return render_template('admin_logo.html', logo_url=logo_url)

@app.route('/api/users', methods=['GET'])
@admin_required
def get_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, role, created_at FROM users ORDER BY username')
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(users)

@app.route('/api/users', methods=['POST'])
@admin_required
def create_user():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    role = data.get('role', 'user')
    if not username or not password:
        return jsonify({'success': False, 'error': 'Username dan password wajib diisi'}), 400
    conn = get_db()
    cursor = conn.cursor()
    try:
        hashed = generate_password_hash(password)
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', (username, hashed, role))
        conn.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({'success': False, 'error': 'Username sudah terdaftar'}), 400
    finally:
        conn.close()

@app.route('/api/users/<int:user_id>/reset', methods=['POST'])
@admin_required
def reset_user_password(user_id):
    data = request.json
    password = data.get('password', '').strip()
    if not password:
        return jsonify({'success': False, 'error': 'Password baru wajib diisi'}), 400
    conn = get_db()
    cursor = conn.cursor()
    hashed = generate_password_hash(password)
    cursor.execute('UPDATE users SET password = ? WHERE id = ?', (hashed, user_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    if session.get('user_id') == user_id:
        return jsonify({'success': False, 'error': 'Tidak bisa menghapus diri sendiri'}), 400
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/')
def index():
    return render_template('index.html')

# ==================== MANAJEMEN WARGA ====================

@app.route('/warga')
def warga():
    return render_template('warga.html')

@app.route('/api/warga', methods=['GET'])
def get_warga():
    conn = get_db()
    cursor = conn.cursor()
    
    search = request.args.get('search', '')
    query = "SELECT * FROM warga WHERE (nama_lengkap LIKE ? OR nik LIKE ? OR no_rt LIKE ?) ORDER BY nama_lengkap"
    search_param = f'%{search}%'
    
    cursor.execute(query, (search_param, search_param, search_param))
    warga_list = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify(warga_list)

@app.route('/api/warga/export', methods=['GET'])
def export_warga():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM warga ORDER BY no_kk, status_keluarga, nama_lengkap')
    warga_list = [dict(row) for row in cursor.fetchall()]

    kepala_map = {}
    for w in warga_list:
        if w.get('status_keluarga') == 'Kepala Keluarga' and w.get('no_kk'):
            kepala_map[w['no_kk']] = w['nama_lengkap']

    for w in warga_list:
        w['nama_kepala_keluarga'] = kepala_map.get(w.get('no_kk', ''), '')
    conn.close()
    return jsonify(warga_list)

@app.route('/api/warga/<int:id>', methods=['GET'])
def get_warga_by_id(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM warga WHERE id = ?', (id,))
    row = cursor.fetchone()
    if row is None:
        conn.close()
        return jsonify({'success': False, 'error': 'Data tidak ditemukan'}), 404

    person = dict(row)
    no_kk = person.get('no_kk') or ''
    if no_kk:
        cursor.execute('SELECT * FROM warga WHERE no_kk = ? AND id != ? ORDER BY status_keluarga, nama_lengkap', (no_kk, id))
        person['family_members'] = [dict(r) for r in cursor.fetchall()]
    else:
        person['family_members'] = []

    conn.close()
    return jsonify(person)

@app.route('/api/warga', methods=['POST'])
def add_warga():
    data = request.json
    # Debug: simpan payload request ke file agar bisa dicek dari browser
    try:
        os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
        raw = request.get_data(as_text=True) or ''
        try:
            import json as _json
            payload_text = _json.dumps(data, ensure_ascii=False, indent=2) if data is not None else raw
        except Exception:
            payload_text = raw
        with open(os.path.join(app.root_path, 'instance', 'last_warga_payload.json'), 'w', encoding='utf-8') as _f:
            _f.write(payload_text)
    except Exception:
        app.logger.exception('Failed writing last_warga_payload.json')
    conn = get_db()
    cursor = conn.cursor()
    nominal = get_iuran_nominal()

    try:
        def insert_person(person):
            cursor.execute('''
                INSERT INTO warga (nik, nama_lengkap, no_kk, tempat_lahir, tanggal_lahir, 
                                  jenis_kelamin, alamat, no_rt, no_rw, no_hp, status_keluarga)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                person['nik'], person['nama_lengkap'], person.get('no_kk', ''),
                person.get('tempat_lahir', ''), person.get('tanggal_lahir', ''),
                person.get('jenis_kelamin', ''), person.get('alamat', ''),
                person.get('no_rt', ''), person.get('no_rw', ''),
                person.get('no_hp', ''), person.get('status_keluarga', '')
            ))
            person_id = cursor.lastrowid
            if person.get('status_keluarga') == 'Kepala Keluarga':
                current_date = datetime.now()
                for i in range(12):
                    bulan = (current_date.month + i - 1) % 12 + 1
                    tahun = current_date.year + ((current_date.month + i - 1) // 12)
                    cursor.execute('''
                        INSERT INTO iuran (warga_id, bulan, tahun, nominal, status)
                        VALUES (?, ?, ?, ?, 'belum bayar')
                    ''', (person_id, bulan, tahun, nominal))
            return person_id

        head = {
            'nik': data['nik'],
            'nama_lengkap': data['nama_lengkap'],
            'no_kk': data.get('no_kk', '').strip(),
            'tempat_lahir': data.get('tempat_lahir', ''),
            'tanggal_lahir': data.get('tanggal_lahir', ''),
            'jenis_kelamin': data.get('jenis_kelamin', ''),
            'alamat': data.get('alamat', ''),
            'no_rt': data.get('no_rt', ''),
            'no_rw': data.get('no_rw', ''),
            'no_hp': data.get('no_hp', ''),
            'status_keluarga': data.get('status_keluarga', '')
        }
        if data.get('members') and not head['no_kk']:
            return jsonify({'success': False, 'error': 'No KK wajib diisi jika menambahkan anggota keluarga'}), 400
        insert_person(head)

        for member in data.get('members', []):
            member_data = {
                'nik': member['nik'],
                'nama_lengkap': member['nama_lengkap'],
                'no_kk': head['no_kk'],
                'tempat_lahir': member.get('tempat_lahir', head['tempat_lahir']),
                'tanggal_lahir': member.get('tanggal_lahir', ''),
                'jenis_kelamin': member.get('jenis_kelamin', ''),
                'alamat': head['alamat'],
                'no_rt': head['no_rt'],
                'no_rw': head['no_rw'],
                'no_hp': member.get('no_hp', head['no_hp']),
                'status_keluarga': member.get('status_keluarga', '')
            }
            insert_person(member_data)

        conn.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({'success': False, 'error': 'NIK sudah terdaftar'}), 400
    finally:
        conn.close()

@app.route('/api/warga/<int:id>', methods=['PUT'])
def update_warga(id):
    data = request.json
    # Debug: simpan payload update ke file agar bisa dicek dari browser
    try:
        os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
        raw = request.get_data(as_text=True) or ''
        try:
            import json as _json
            payload_text = _json.dumps(data, ensure_ascii=False, indent=2) if data is not None else raw
        except Exception:
            payload_text = raw
        with open(os.path.join(app.root_path, 'instance', 'last_warga_payload.json'), 'w', encoding='utf-8') as _f:
            _f.write(payload_text)
    except Exception:
        app.logger.exception('Failed writing last_warga_payload.json')
    conn = get_db()
    cursor = conn.cursor()
    nominal = get_iuran_nominal()

    try:
        cursor.execute('''
            UPDATE warga SET nik=?, nama_lengkap=?, no_kk=?, tempat_lahir=?, 
            tanggal_lahir=?, jenis_kelamin=?, alamat=?, no_rt=?, no_rw=?, 
            no_hp=?, status_keluarga=?
            WHERE id=?
        ''', (
            data['nik'], data['nama_lengkap'], data.get('no_kk', '').strip(),
            data.get('tempat_lahir', ''), data.get('tanggal_lahir', ''),
            data.get('jenis_kelamin', ''), data.get('alamat', ''),
            data.get('no_rt', ''), data.get('no_rw', ''),
            data.get('no_hp', ''), data.get('status_keluarga', ''), id
        ))
        if data.get('members') and not data.get('no_kk', '').strip():
            return jsonify({'success': False, 'error': 'No KK wajib diisi jika menambahkan anggota keluarga'}), 400

        for member in data.get('members', []):
            cursor.execute('''
                INSERT INTO warga (nik, nama_lengkap, no_kk, tempat_lahir, tanggal_lahir,
                                  jenis_kelamin, alamat, no_rt, no_rw, no_hp, status_keluarga)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                member['nik'], member['nama_lengkap'], data.get('no_kk', ''),
                member.get('tempat_lahir', ''), member.get('tanggal_lahir', ''),
                member.get('jenis_kelamin', ''), data.get('alamat', ''),
                data.get('no_rt', ''), data.get('no_rw', ''),
                member.get('no_hp', ''), member.get('status_keluarga', '')
            ))

        conn.commit()
        return jsonify({'success': True})
    except sqlite3.IntegrityError:
        conn.rollback()
        return jsonify({'success': False, 'error': 'NIK sudah terdaftar'}), 400
    finally:
        conn.close()

@app.route('/api/warga/<int:id>', methods=['DELETE'])
def delete_warga(id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM warga WHERE id=?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ==================== MANAJEMEN IURAN ====================

@app.route('/iuran')
def iuran():
    return render_template('iuran.html')

@app.route('/api/iuran', methods=['GET'])
def get_iuran():
    conn = get_db()
    cursor = conn.cursor()
    
    warga_id = request.args.get('warga_id')
    bulan = request.args.get('bulan')
    tahun = request.args.get('tahun', datetime.now().year)
    
    if warga_id:
        cursor.execute('''
            SELECT i.*, w.nama_lengkap, w.nik, w.no_rt 
            FROM iuran i 
            JOIN warga w ON i.warga_id = w.id 
            WHERE warga_id = ? AND tahun = ?
            ORDER BY bulan
        ''', (warga_id, tahun))
    else:
        query = '''
            SELECT i.*, w.nama_lengkap, w.nik, w.no_rt 
            FROM iuran i 
            JOIN warga w ON i.warga_id = w.id 
            WHERE w.status_keluarga = 'Kepala Keluarga' AND tahun = ?
        '''
        params = [tahun]
        if bulan:
            query += " AND bulan = ?"
            params.append(bulan)
        query += " ORDER BY w.no_rt, w.nama_lengkap, i.bulan"
        cursor.execute(query, params)
    
    iuran_list = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify(iuran_list)

@app.route('/api/iuran/bayar', methods=['POST'])
def bayar_iuran():
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE iuran 
        SET status = 'lunas', 
            tanggal_bayar = ?,
            keterangan = ?
        WHERE id = ?
    ''', (datetime.now().date(), data.get('keterangan', ''), data['iuran_id']))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/iuran/batalkan', methods=['POST'])
def batalkan_iuran():
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE iuran 
        SET status = 'belum bayar', 
            tanggal_bayar = NULL,
            keterangan = ''
        WHERE id = ?
    ''', (data['iuran_id'],))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/pengaturan/iuran', methods=['GET'])
def get_pengaturan_iuran():
    nominal = get_iuran_nominal()
    return jsonify({'nominal': nominal})

@app.route('/api/pengaturan/iuran', methods=['POST'])
def update_pengaturan_iuran():
    data = request.json
    update_iuran_nominal(data['nominal'])
    
    # Update semua iuran yang belum lunas dengan nominal baru
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE iuran SET nominal = ? WHERE status = 'belum bayar'
    ''', (data['nominal'],))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/pengaturan/iuran/generate', methods=['POST'])
def generate_iuran():
    data = request.json
    tahun = int(data.get('tahun', datetime.now().year))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM warga WHERE status_keluarga = 'Kepala Keluarga'")
    kepala_ids = [row['id'] for row in cursor.fetchall()]
    nominal = get_iuran_nominal()
    for warga_id in kepala_ids:
        for bulan in range(1, 13):
            cursor.execute('''
                INSERT OR IGNORE INTO iuran (warga_id, bulan, tahun, nominal, status)
                VALUES (?, ?, ?, ?, 'belum bayar')
            ''', (warga_id, bulan, tahun, nominal))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

# ==================== LAPORAN ====================

@app.route('/laporan')
def laporan():
    return render_template('laporan.html')

@app.route('/api/laporan/rekap', methods=['GET'])
def get_rekap():
    bulan = request.args.get('bulan', datetime.now().month)
    tahun = request.args.get('tahun', datetime.now().year)
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Total warga
    cursor.execute('SELECT COUNT(*) as total FROM warga')
    total_warga = cursor.fetchone()['total']
    
    # Total iuran bulan ini (hitung per kepala keluarga / satu KK)
    cursor.execute('''
        SELECT COUNT(*) as total, 
               SUM(CASE WHEN i.status = 'lunas' THEN 1 ELSE 0 END) as lunas,
               SUM(CASE WHEN i.status = 'belum bayar' THEN 1 ELSE 0 END) as belum_bayar
        FROM iuran i
        JOIN warga w ON i.warga_id = w.id
        WHERE w.status_keluarga = 'Kepala Keluarga' AND i.bulan = ? AND i.tahun = ?
    ''', (bulan, tahun))
    iuran_stats = dict(cursor.fetchone())
    
    # Total pemasukan
    cursor.execute('''
        SELECT SUM(nominal) as total_pemasukan 
        FROM iuran 
        WHERE status = 'lunas' AND bulan = ? AND tahun = ?
    ''', (bulan, tahun))
    pemasukan = cursor.fetchone()['total_pemasukan'] or 0
    
    conn.close()
    
    return jsonify({
        'total_warga': total_warga,
        'total_iuran': iuran_stats['total'] or 0,
        'lunas': iuran_stats['lunas'] or 0,
        'belum_bayar': iuran_stats['belum_bayar'] or 0,
        'total_pemasukan': pemasukan,
        'bulan': bulan,
        'tahun': tahun
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)