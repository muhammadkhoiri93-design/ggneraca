from flask import Flask, render_template, request, redirect, send_file, flash, url_for, session
from functools import wraps
import sqlite3
import csv
import os
import pandas as pd
import io
import base64
import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import secrets
import hashlib
import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(16)

DATABASE = 'database.db'

# ================= HELPER FUNCTIONS =================
def get_db_connection():
    """Membuat koneksi ke database"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    """Hash password dengan salt"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return f"{salt}${password_hash}"

def verify_password(password, password_hash):
    """Verifikasi password dengan hash yang tersimpan"""
    try:
        salt, stored_hash = password_hash.split('$')
        return hashlib.sha256((password + salt).encode()).hexdigest() == stored_hash
    except (ValueError, AttributeError):
        return False

def login_required(f):
    """Dekorator untuk memproteksi halaman yang membutuhkan login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Silakan login terlebih dahulu.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def init_db():
    """Inisialisasi database dengan tabel users jika belum ada"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Buat tabel users jika belum ada
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Cek apakah admin sudah ada
    cursor.execute('SELECT id FROM users WHERE username=?', ('admin',))
    if not cursor.fetchone():
        default_pw = hash_password('admin123')
        cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', ('admin', default_pw))
        print("Default admin created (username: admin, password: admin123)")
    
    conn.commit()
    conn.close()

# Initialize database on startup
init_db()

# Database is managed by migrate.py. Run `python migrate.py` to create/upgrade the database.

# ================= AUTHENTICATION =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash("Username dan password harus diisi.", "danger")
            return redirect(url_for('login'))
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, password_hash FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and verify_password(password, user['password_hash']):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f"Selamat datang, {user['username']}!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Username atau password salah.", "danger")
            return redirect(url_for('login'))
    
    # Jika sudah login, redirect ke dashboard
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "info")
    return redirect(url_for('index'))

# ================= USER MANAGEMENT ================
@app.route("/users", methods=["GET", "POST"])
@login_required
def users():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == "POST":
        # Tambah user baru
        new_username = request.form.get('username', '').strip()
        new_password = request.form.get('password', '')
        
        if not new_username or not new_password:
            flash("Username dan password harus diisi.", "danger")
            return redirect(url_for('users'))
        
        if len(new_password) < 6:
            flash("Password minimal 6 karakter.", "danger")
            return redirect(url_for('users'))
        
        try:
            password_hash = hash_password(new_password)
            cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', 
                          (new_username, password_hash))
            conn.commit()
            flash(f"User '{new_username}' berhasil ditambahkan.", "success")
        except sqlite3.IntegrityError:
            flash(f"Username '{new_username}' sudah digunakan.", "danger")
        
        return redirect(url_for('users'))
    
    # GET - tampilkan daftar user
    cursor.execute('SELECT id, username, created_at FROM users ORDER BY id')
    users_list = cursor.fetchall()
    conn.close()
    
    return render_template("users.html", users=users_list)

@app.route("/users/delete/<int:id>", methods=["POST"])
@login_required
def delete_user(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Cek apakah user yang akan dihapus adalah diri sendiri
    if 'user_id' in session and session['user_id'] == id:
        flash("Tidak dapat menghapus akun sendiri.", "danger")
        return redirect(url_for('users'))
    
    cursor.execute('SELECT username FROM users WHERE id = ?', (id,))
    user = cursor.fetchone()
    
    if user:
        cursor.execute('DELETE FROM users WHERE id = ?', (id,))
        conn.commit()
        flash(f"User '{user['username']}' berhasil dihapus.", "success")
    else:
        flash("User tidak ditemukan.", "warning")
    
    conn.close()
    return redirect(url_for('users'))

# ================= HOME =================
@app.route("/")
def index():
    # Kirim info user ke template jika sudah login
    current_user = session.get('username', None)
    return render_template("index.html", current_user=current_user)
# ================= dashboard =================
@app.route("/dashboard")
@login_required
def dashboard():
    # Kirim info user ke template jika sudah login
    current_user = session.get('username', None)
    
    # Hitung statistik untuk dashboard
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get current month's income and expense
    current_month = datetime.datetime.now().strftime('%Y-%m')
    cursor.execute('''
        SELECT 
            SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) as month_masuk,
            SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as month_keluar
        FROM transaksi 
        WHERE substr(tanggal, 1, 7) = ?
    ''', (current_month,))
    month_data = cursor.fetchone()
    month_masuk = month_data['month_masuk'] or 0
    month_keluar = month_data['month_keluar'] or 0
    
    conn.close()
    
    return render_template("dashboard.html", 
                          current_user=current_user,
                          month_masuk=month_masuk,
                          month_keluar=month_keluar)

# ================= TAMBAH TRANSAKSI =================
@app.route("/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    if request.method == "POST":
        # Get form data from the new unified form
        tanggal = request.form.get('tanggal', '')
        jenis = request.form.get('jenis', '')
        kategori = request.form.get('kategori', '')
        deskripsi = request.form.get('deskripsi', '')
        try:
            jumlah = float(request.form.get('jumlah', '0'))
        except (ValueError, TypeError):
            flash("Jumlah harus berupa angka.", "danger")
            return redirect("/tambah")

        # Validate required fields
        if not tanggal or not jenis or not kategori or not deskripsi or jumlah <= 0:
            flash("Semua field wajib diisi dengan benar.", "danger")
            return redirect("/tambah")

        # Insert into database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO transaksi (tanggal, deskripsi, kategori, jenis, jumlah)
        VALUES (?, ?, ?, ?, ?)
        ''', (tanggal, deskripsi, kategori, jenis, jumlah))

        conn.commit()
        conn.close()

        flash("Transaksi berhasil ditambahkan.", "success")
        return redirect("/laporan")

    # GET - render the tambah page
    return render_template("tambah.html")

@app.route("/edit/<int:id>", methods=["GET","POST"])
@login_required
def edit(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == "POST":
        tanggal = request.form['tanggal']
        deskripsi = request.form['deskripsi']
        kategori = request.form['kategori']
        jenis = request.form['jenis']
        try:
            jumlah = float(request.form['jumlah'])
        except (ValueError, TypeError):
            flash("Jumlah harus berupa angka.", "danger")
            return redirect(url_for('edit', id=id))
        cursor.execute('UPDATE transaksi SET tanggal=?, deskripsi=?, kategori=?, jenis=?, jumlah=? WHERE id=?',
                       (tanggal, deskripsi, kategori, jenis, jumlah, id))
        conn.commit()
        conn.close()
        flash("Transaksi diperbarui.", "success")
        return redirect("/laporan")
    cursor.execute('SELECT * FROM transaksi WHERE id=?', (id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        flash("Transaksi tidak ditemukan.", "warning")
        return redirect("/laporan")
    return render_template("edit.html", transaksi=row)

@app.route("/delete/<int:id>", methods=["POST"])
@login_required
def delete(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM transaksi WHERE id=?', (id,))
    conn.commit()
    conn.close()
    flash("Transaksi dihapus.", "info")
    return redirect("/laporan")

# ================= AMBIL DATA =================
def get_data(filters=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM transaksi"
    params = []
    if filters:
        clauses = []
        if filters.get('jenis') and filters['jenis'] != 'all':
            clauses.append("jenis = ?"); params.append(filters['jenis'])
        if filters.get('kategori') and filters['kategori'] != 'all':
            clauses.append("kategori = ?"); params.append(filters['kategori'])
        if filters.get('dari'):
            clauses.append("tanggal >= ?"); params.append(filters['dari'])
        if filters.get('sampai'):
            clauses.append("tanggal <= ?"); params.append(filters['sampai'])
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# ================= ARUS KAS =================
@app.route("/laporan")
@login_required
def laporan():
    jenis = request.args.get('jenis', 'all')
    kategori = request.args.get('kategori', 'all')
    dari = request.args.get('dari', '')
    sampai = request.args.get('sampai', '')
    filters = {'jenis': jenis, 'kategori': kategori, 'dari': dari, 'sampai': sampai}

    data = get_data(filters)

    total_masuk = sum(d['jumlah'] for d in data if d['jenis'] == "masuk")
    total_keluar = sum(d['jumlah'] for d in data if d['jenis'] == "keluar")
    saldo = total_masuk - total_keluar

    return render_template(
        "laporan.html",
        data=data,
        masuk=total_masuk,
        keluar=total_keluar,
        saldo=saldo,
        current_filter_jenis=jenis,
        current_filter_kategori=kategori,
        current_filter_dari=dari,
        current_filter_sampai=sampai
    )

# ================= LABA RUGI (SAK Compliant) =================
@app.route("/laba_rugi")
@login_required
def laba_rugi():
    import datetime
    
    # Get period filter parameters
    periode = request.args.get('periode', 'bulanan')  # harian, bulanan, triwulan, tahunan
    tahun = request.args.get('tahun', str(datetime.datetime.now().year))
    bulan = request.args.get('bulan', str(datetime.datetime.now().month))
    
    try:
        tahun = int(tahun)
        bulan = int(bulan)
    except (ValueError, TypeError):
        tahun = datetime.datetime.now().year
        bulan = datetime.datetime.now().month
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get available years from data
    cursor.execute("SELECT DISTINCT substr(tanggal, 1, 4) as tahun FROM transaksi ORDER BY tahun DESC")
    available_years = [row['tahun'] for row in cursor.fetchall()]
    
    # Build date filter based on period type
    date_filter = ""
    filter_params = []
    
    if periode == 'harian':
        # Filter by specific month
        date_filter = "AND substr(tanggal, 1, 7) = ?"
        filter_params = [f"{tahun}-{bulan:02d}"]
    elif periode == 'bulanan':
        # Filter by year - will group by month
        date_filter = "AND substr(tanggal, 1, 4) = ?"
        filter_params = [str(tahun)]
    elif periode == 'triwulan':
        # Filter by year - will group by triwulan
        date_filter = "AND substr(tanggal, 1, 4) = ?"
        filter_params = [str(tahun)]
    # For tahunan, no date filter - show all data
    
    # Category mappings for SAK compliance
    # Pendapatan (Revenue) categories
    kategori_pendapatan_map = {
        'fotocopy': 'Pendapatan Fotocopy',
        'print': 'Pendapatan Print',
        'jilid': 'Pendapatan Jilid',
        'laminating': 'Pendapatan Laminating',
        'desain': 'Pendapatan Desain Grafis',
        'banner': 'Pendapatan Cetak Banner',
        'stiker': 'Pendapatan Cetak Stiker',
        'foto': 'Pendapatan Foto',
        'penjualan_lain': 'Pendapatan Lainnya'
    }
    
    # HPP (Cost of Goods Sold) categories - direct costs
    kategori_hpp_map = {
        'kertas': 'Pembelian Kertas',
        'tinta': 'Pembelian Tinta/Toner'
    }
    
    # Beban Operasional (Operating Expenses) categories
    beban_operasional_map = {
        'biaya_utilitas': {
            'nama': 'Beban Utilitas',
            'kategori': ['listrik', 'internet']
        },
        'biaya_karyawan': {
            'nama': 'Beban Gaji Karyawan',
            'kategori': ['gaji']
        },
        'biaya_perawatan': {
            'nama': 'Beban Perawatan & Pemeliharaan',
            'kategori': ['maintenance']
        },
        'biaya_sewa': {
            'nama': 'Beban Sewa',
            'kategori': ['sewa']
        },
        'biaya_transport': {
            'nama': 'Beban Transportasi',
            'kategori': ['transport']
        },
        'biaya_konsumsi': {
            'nama': 'Beban Konsumsi',
            'kategori': ['konsumsi']
        },
        'beban_lainnya': {
            'nama': 'Beban Lainnya',
            'kategori': ['lainnya']
        }
    }
    
    # Get all transactions for the period
    if date_filter:
        query = f"SELECT * FROM transaksi WHERE 1=1 {date_filter} ORDER BY tanggal DESC"
        cursor.execute(query, filter_params)
    else:
        cursor.execute("SELECT * FROM transaksi ORDER BY tanggal DESC")
    
    all_data = cursor.fetchall()
    conn.close()
    
    # Calculate totals by category
    pendapatan = 0
    hpp = 0
    beban = 0
    
    # Detailed breakdown
    kategori_pendapatan = {}
    kategori_hpp = {}
    beban_operasional = {}
    detail_pengeluaran = []
    
    for d in all_data:
        jumlah = d['jumlah']
        kategori = d['kategori']
        jenis = d['jenis']
        
        if jenis == 'masuk':
            # Check if it's revenue (pendapatan)
            if kategori in kategori_pendapatan_map:
                pendapatan += jumlah
                if kategori not in kategori_pendapatan:
                    kategori_pendapatan[kategori] = 0
                kategori_pendapatan[kategori] += jumlah
            # Some income might be classified as HPP reduction (unlikely but handle it)
        elif jenis == 'keluar':
            # Check if it's HPP (direct cost)
            if kategori in kategori_hpp_map:
                hpp += jumlah
                if kategori not in kategori_hpp:
                    kategori_hpp[kategori] = 0
                kategori_hpp[kategori] += jumlah
            else:
                # It's operating expense (beban usaha)
                beban += jumlah
                detail_pengeluaran.append({
                    'tanggal': d['tanggal'],
                    'kategori': kategori,
                    'deskripsi': d['deskripsi'],
                    'jumlah': jumlah
                })
                
                # Categorize into beban operasional groups
                for grup_key, grup_info in beban_operasional_map.items():
                    if kategori in grup_info['kategori']:
                        if grup_key not in beban_operasional:
                            beban_operasional[grup_key] = {
                                'nama': grup_info['nama'],
                                'total': 0,
                                'rincian': {}
                            }
                        beban_operasional[grup_key]['total'] += jumlah
                        if kategori not in beban_operasional[grup_key]['rincian']:
                            beban_operasional[grup_key]['rincian'][kategori] = 0
                        beban_operasional[grup_key]['rincian'][kategori] += jumlah
                        break
    
    # Calculate laba
    laba_kotor = pendapatan - hpp
    laba_bersih = laba_kotor - beban
    
    # Format kategori_pendapatan for template
    kategori_pendapatan_list = []
    for kat_key, jumlah in kategori_pendapatan.items():
        kategori_pendapatan_list.append({
            'nama': kategori_pendapatan_map.get(kat_key, kat_key),
            'jumlah': jumlah
        })
    
    # Format kategori_hpp for template
    kategori_hpp_list = []
    for kat_key, jumlah in kategori_hpp.items():
        kategori_hpp_list.append({
            'nama': kategori_hpp_map.get(kat_key, kat_key),
            'jumlah': jumlah
        })
    
    # Format beban_operasional for template
    beban_operasional_list = []
    for grup_key, grup_data in beban_operasional.items():
        rincian_list = []
        for kat_key, jumlah in grup_data['rincian'].items():
            rincian_list.append({
                'nama': kat_key.replace('_', ' ').title(),
                'jumlah': jumlah
            })
        beban_operasional_list.append({
            'nama': grup_data['nama'],
            'jumlah': grup_data['total'],
            'rincian': rincian_list
        })
    
    # Get month name for display
    nama_bulan = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 
                  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'][bulan - 1]
    
    return render_template(
        "laba_rugi.html",
        # Main figures
        pendapatan=pendapatan,
        hpp=hpp,
        beban=beban,
        laba_kotor=laba_kotor,
        laba_bersih=laba_bersih,
        # Breakdown data
        kategori_pendapatan=kategori_pendapatan_list,
        kategori_hpp=kategori_hpp_list,
        beban_operasional=beban_operasional_list,
        detail_pengeluaran=detail_pengeluaran,
        # Period info
        periode=periode,
        tahun=tahun,
        bulan=bulan,
        nama_bulan=nama_bulan,
        available_years=available_years
    )


# ================= EXPORT LABA RUGI =================
@app.route("/export_laba_rugi")
@login_required
def export_laba_rugi():
    import csv
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all transactions
    cursor.execute("SELECT * FROM transaksi ORDER BY tanggal DESC")
    data = cursor.fetchall()
    conn.close()
    
    if not os.path.exists("exports"):
        os.makedirs("exports")
    
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    file_path = f"exports/laba_rugi_{timestamp}.csv"
    
    with open(file_path, mode="w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        # Write header
        writer.writerow(["LAPORAN LABA RUGI - Percetakan Pak Boss - Dimoro Group"])
        writer.writerow(["Disusun sesuai Standar Akuntansi Keuangan (SAK)"])
        writer.writerow([])
        writer.writerow(["Tanggal", "Deskripsi", "Kategori", "Jenis", "Jumlah"])
        
        for d in data:
            writer.writerow([d['tanggal'], d['deskripsi'], d['kategori'], d['jenis'], d['jumlah']])
    
    return send_file(file_path, as_attachment=True)

# ================= NERACA (SAK Compliant) =================
@app.route("/neraca")
@login_required
def neraca():
    import datetime
    
    # Get period filter parameters
    periode = request.args.get('periode', 'harian')  # harian (bulanan), triwulan, tahunan
    tahun = request.args.get('tahun', str(datetime.datetime.now().year))
    bulan = request.args.get('bulan', str(datetime.datetime.now().month))
    
    try:
        tahun = int(tahun)
        bulan = int(bulan)
    except (ValueError, TypeError):
        tahun = datetime.datetime.now().year
        bulan = datetime.datetime.now().month
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get available years from data
    cursor.execute("SELECT DISTINCT substr(tanggal, 1, 4) as tahun FROM transaksi ORDER BY tahun DESC")
    available_years = [row['tahun'] for row in cursor.fetchall()]
    
    # Build date filter based on period type
    date_filter = ""
    filter_params = []
    
    if periode == 'harian':
        # Filter by specific month (cumulative up to that month)
        date_filter = "AND substr(tanggal, 1, 7) <= ?"
        filter_params = [f"{tahun}-{bulan:02d}"]
    elif periode == 'triwulan':
        # Filter by year (cumulative up to end of year)
        date_filter = "AND substr(tanggal, 1, 4) <= ?"
        filter_params = [str(tahun)]
    # For tahunan, no date filter - show all cumulative data
    
    # Get all transactions for the period (cumulative)
    if date_filter:
        query = f"SELECT * FROM transaksi WHERE 1=1 {date_filter} ORDER BY tanggal DESC"
        cursor.execute(query, filter_params)
    else:
        cursor.execute("SELECT * FROM transaksi ORDER BY tanggal DESC")
    
    all_data = cursor.fetchall()
    conn.close()
    
    # kalkulasi Kas from transactions (cumulative)
    kas = sum(d['jumlah'] if d['jenis'] == 'masuk' else -d['jumlah'] for d in all_data)
    
    # Aset Lancar
    saldo_bank = 0  # Belum ada transaksi bank terpisah
    piutang = 0  # Belum ada data piutang
    persediaan_bahan = 0  # Dari pembelian kertas & tinta (HPP items)
    
    # Calculate persediaan from HPP categories (kertas & tinta)
    for d in all_data:
        if d['jenis'] == 'keluar' and d['kategori'] in ['kertas', 'tinta']:
            persediaan_bahan += d['jumlah']
    
    # Aset Tetap
    peralatan = 0  # Belum ada data peralatan
    inventaris = 0  # Belum ada data inventaris
    
    # Total Aset Lancar
    total_aset_lancar = kas + saldo_bank + piutang + persediaan_bahan
    
    # Total Aset Tetap
    total_aset_tetap = peralatan + inventaris
    
    # Total Aset
    total_aset = total_aset_lancar + total_aset_tetap
    
    # Kewajiban
    utang_usaha = 0  # Belum ada data utang
    utang_bank = 0  # Belum ada data utang bank
    beban_dibayar_dulu = 0  # Belum ada data beban dibayar dulu
    
    # Total Kewajiban
    total_kewajiban = utang_usaha + utang_bank + beban_dibayar_dulu
    
    # Modal
    modal_awal = 0  # Belum ada data modal awal
    laba_ditahan = 0  # Belum ada data laba ditahan
    
    # Hitung laba berjalan dari transaksi (cumulative)
    pendapatan = sum(d['jumlah'] for d in all_data if d['jenis'] == 'masuk')
    hpp = sum(d['jumlah'] for d in all_data if d['jenis'] == 'keluar' and d['kategori'] in ['kertas', 'tinta'])
    beban = sum(d['jumlah'] for d in all_data if d['jenis'] == 'keluar' and d['kategori'] not in ['kertas', 'tinta'])
    laba_berjalan = pendapatan - hpp - beban
    
    # Total Modal
    total_modal = modal_awal + laba_ditahan + laba_berjalan
    
    # Total Kewajiban & Modal
    total_kewajiban_modal = total_kewajiban + total_modal
    
    # Check if balance sheet balances
    selisih = total_aset - total_kewajiban_modal
    is_balanced = abs(selisih) < 0.01
    
    # Format Aset Lancar for template
    aset_lancar = []
    if kas != 0:
        aset_lancar.append({'nama': 'Kas', 'jumlah': kas})
    if saldo_bank != 0:
        aset_lancar.append({'nama': 'Saldo Bank', 'jumlah': saldo_bank})
    if piutang != 0:
        aset_lancar.append({'nama': 'Piutang Usaha', 'jumlah': piutang})
    if persediaan_bahan != 0:
        aset_lancar.append({'nama': 'Persediaan Bahan Baku', 'jumlah': persediaan_bahan})
    
    # Format Aset Tetap for template
    aset_tetap = []
    if peralatan != 0:
        aset_tetap.append({'nama': 'Peralatan Percetakan', 'jumlah': peralatan})
    if inventaris != 0:
        aset_tetap.append({'nama': 'Inventaris Toko', 'jumlah': inventaris})
    
    # Format Kewajiban for template
    kewajiban = []
    if utang_usaha != 0:
        kewajiban.append({'nama': 'Utang Usaha', 'jumlah': utang_usaha})
    if utang_bank != 0:
        kewajiban.append({'nama': 'Utang Bank', 'jumlah': utang_bank})
    if beban_dibayar_dulu != 0:
        kewajiban.append({'nama': 'Beban Dibayar Dimuka', 'jumlah': beban_dibayar_dulu})
    
    # Format Modal for template
    modal = []
    if modal_awal != 0:
        modal.append({'nama': 'Modal Awal', 'jumlah': modal_awal})
    if laba_ditahan != 0:
        modal.append({'nama': 'Laba Ditahan', 'jumlah': laba_ditahan})
    if laba_berjalan != 0:
        modal.append({'nama': 'Laba Berjalan', 'jumlah': laba_berjalan})
    
    # Rincian Aset
    rincian_aset = []
    for item in aset_lancar:
        rincian_aset.append({'kategori': 'lancar', 'keterangan': item['nama'], 'jumlah': item['jumlah']})
    for item in aset_tetap:
        rincian_aset.append({'kategori': 'tetap', 'keterangan': item['nama'], 'jumlah': item['jumlah']})
    
    # Calculate ratios
    current_ratio = total_aset_lancar / total_kewajiban if total_kewajiban > 0 else 0
    debt_ratio = total_kewajiban / total_aset if total_aset > 0 else 0
    equity_ratio = total_modal / total_aset if total_aset > 0 else 0
    debt_to_equity = total_kewajiban / total_modal if total_modal > 0 else 0
    
    # Get month name for display
    nama_bulan = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 
                  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'][bulan - 1]
    
    return render_template(
        "neraca.html",
        # Main figures
        total_aset=total_aset,
        total_aset_lancar=total_aset_lancar,
        total_aset_tetap=total_aset_tetap,
        total_kewajiban=total_kewajiban,
        total_modal=total_modal,
        total_kewajiban_modal=total_kewajiban_modal,
        is_balanced=is_balanced,
        selisih=selisih,
        # Aset details
        aset_lancar=aset_lancar,
        aset_tetap=aset_tetap,
        rincian_aset=rincian_aset,
        # Kewajiban details
        kewajiban=kewajiban,
        # Modal details
        modal=modal,
        # Ratios
        current_ratio=current_ratio,
        debt_ratio=debt_ratio,
        equity_ratio=equity_ratio,
        debt_to_equity=debt_to_equity,
        # Period info
        periode=periode,
        tahun=tahun,
        bulan=bulan,
        nama_bulan=nama_bulan,
        available_years=available_years
    )


# ================= EXPORT NERACA =================
@app.route("/export_neraca")
@login_required
def export_neraca():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all transactions
    cursor.execute("SELECT * FROM transaksi ORDER BY tanggal DESC")
    data = cursor.fetchall()
    conn.close()
    
    if not os.path.exists("exports"):
        os.makedirs("exports")
    
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    file_path = f"exports/neraca_{timestamp}.csv"
    
    with open(file_path, mode="w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        # Write header
        writer.writerow(["NERACA / LAPORAN POSISI KEUANGAN - Percetakan Pak Boss - Dimoro Group"])
        writer.writerow(["Disusun sesuai Standar Akuntansi Keuangan (SAK)"])
        writer.writerow([])
        writer.writerow(["Tanggal", "Deskripsi", "Kategori", "Jenis", "Jumlah"])
        
        for d in data:
            writer.writerow([d['tanggal'], d['deskripsi'], d['kategori'], d['jenis'], d['jumlah']])
    
    return send_file(file_path, as_attachment=True)





# ================= PRODUK / PRICELIST =================
@app.route("/produk", methods=["GET", "POST"])
@login_required
def produk():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == "POST":
        # Handle file upload
        if 'file' not in request.files:
            flash("Tidak ada file yang diupload.", "danger")
            return redirect(url_for('produk'))
        
        file = request.files['file']
        if file.filename == '':
            flash("Tidak ada file yang dipilih.", "danger")
            return redirect(url_for('produk'))
        
        if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
            try:
                # Baca file Excel langsung ke memory (tidak perlu simpan ke file temporary)
                import io
                file_content = io.BytesIO(file.read())
                
                # Baca file Excel - coba semua sheet jika 'Price list' tidak ada
                df = None
                try:
                    df = pd.read_excel(file_content, sheet_name='Price list', header=0)
                except ValueError:
                    # Jika sheet 'Price list' tidak ditemukan, coba sheet pertama
                    file_content.seek(0)  # Reset pointer ke awal
                    excel_file = pd.ExcelFile(file_content)
                    sheet_name = excel_file.sheet_names[0] if excel_file.sheet_names else None
                    if sheet_name:
                        df = pd.read_excel(file_content, sheet_name=sheet_name, header=0)
                    else:
                        raise ValueError("File Excel tidak memiliki sheet")
                
                # Bersihkan data
                inserted = 0
                skipped = 0
                
                # Normalisasi nama kolom (hapus spasi, lowercase untuk matching)
                df.columns = df.columns.str.strip()
                
                for _, row in df.iterrows():
                    # Ambil data dari kolom yang sesuai (coba berbagai variasi nama kolom)
                    kategori = ''
                    jenis = ''
                    harga_str = '0'
                    
                    # Cari kolom Kategori
                    for col in df.columns:
                        if 'kategori' in col.lower():
                            kategori = str(row.get(col, '')).strip()
                            break
                    
                    # Cari kolom Jenis
                    for col in df.columns:
                        if 'jenis' in col.lower():
                            jenis = str(row.get(col, '')).strip()
                            break
                    
                    # Cari kolom Harga
                    for col in df.columns:
                        if 'harga' in col.lower():
                            harga_str = str(row.get(col, '0')).strip()
                            break
                    
                    # Cari kolom Satuan (jika ada)
                    satuan = 'pcs'  # default
                    for col in df.columns:
                        if 'satuan' in col.lower():
                            satuan_from_file = str(row.get(col, '')).strip().lower()
                            if satuan_from_file and satuan_from_file != 'nan':
                                satuan = satuan_from_file
                            break
                    
                    # Skip baris kosong
                    if not kategori or not jenis or kategori == 'nan' or jenis == 'nan' or not kategori.strip() or not jenis.strip():
                        skipped += 1
                        continue
                    
                    # Parse harga (hapus Rp, titik, koma)
                    harga_str = harga_str.replace('Rp', '').replace('Rp', '').replace('.', '').replace(',', '.').strip()
                    
                    # Handle "Mulai" prefix
                    if 'Mulai' in harga_str or 'mulai' in harga_str:
                        harga_str = harga_str.replace('Mulai', '').replace('mulai', '').strip()
                    
                    try:
                        harga = float(harga_str)
                    except ValueError:
                        print(f"Cannot parse price: {harga_str} for {jenis}")
                        skipped += 1
                        continue
                    
                    # Simpan ke database
                    cursor.execute('''
                        INSERT INTO produk (kategori, jenis, harga, satuan)
                        VALUES (?, ?, ?, ?)
                    ''', (kategori.strip(), jenis.strip(), harga, satuan))
                    inserted += 1
                
                conn.commit()
                
                flash(f"Berhasil import {inserted} produk. {skipped} baris dilewati.", "success")
                
            except Exception as e:
                import traceback
                error_msg = f"Error saat import file: {str(e)}"
                print(f"IMPORT ERROR: {error_msg}")
                print(traceback.format_exc())
                flash(error_msg, "danger")
        else:
            flash("Format file harus Excel (.xlsx atau .xls)", "danger")
        
        return redirect(url_for('produk'))
    
    # GET - tampilkan daftar produk
    cursor.execute('SELECT * FROM produk ORDER BY kategori, jenis')
    produk_list = cursor.fetchall()
    conn.close()
    
    return render_template("produk.html", produk=produk_list)

@app.route("/produk/delete/<int:id>", methods=["POST"])
@login_required
def delete_produk(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM produk WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash("Produk berhasil dihapus.", "success")
    return redirect(url_for('produk'))

@app.route("/produk/delete-all", methods=["POST"])
@login_required
def delete_all_produk():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM produk')
    conn.commit()
    conn.close()
    flash("Semua produk berhasil dihapus.", "success")
    return redirect(url_for('produk'))

@app.route("/api/produk")
@login_required
def api_produk():
    """API endpoint untuk mendapatkan daftar produk dalam format JSON"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM produk ORDER BY kategori, jenis')
    produk_list = cursor.fetchall()
    conn.close()
    
    # Convert to JSON
    produk_data = []
    for p in produk_list:
        produk_data.append({
            'id': p['id'],
            'kategori': p['kategori'],
            'jenis': p['jenis'],
            'harga': p['harga'],
            'satuan': p['satuan']
        })
    
    return {'produk': produk_data}





# ================= GRAFIK =================
@app.route("/grafik")
@login_required
def grafik():
    data = get_data()

    if not data:
        return render_template("grafik.html", img_data=None)

    masuk = sum(d['jumlah'] for d in data if d['jenis'] == "masuk")
    keluar = sum(d['jumlah'] for d in data if d['jenis'] == "keluar")

    labels = ['Masuk', 'Keluar']
    values = [masuk, keluar]

    fig, ax = plt.subplots()
    ax.bar(labels, values)
    ax.set_title("Grafik Arus Kas")

    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    plt.close(fig)

    buf.seek(0)

    img_data = base64.b64encode(
        buf.getvalue()
    ).decode('utf-8')

    return render_template(
        "grafik.html",
        img_data=img_data
    )

# ================= LAPORAN BERKALA (BULANAN, TRIWULAN, TAHUNAN) =================
@app.route("/laporan_berkala")
@login_required
def laporan_berkala():
    # Get filter parameters
    tahun = request.args.get('tahun', str(datetime.datetime.now().year))
    periode = request.args.get('periode', 'bulanan')  # bulanan, triwulan, tahunan
    bulan = request.args.get('bulan', str(datetime.datetime.now().month))
    
    try:
        tahun = int(tahun)
        bulan = int(bulan)
    except (ValueError, TypeError):
        tahun = datetime.datetime.now().year
        bulan = datetime.datetime.now().month
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get available years from data
    cursor.execute("SELECT DISTINCT substr(tanggal, 1, 4) as tahun FROM transaksi ORDER BY tahun DESC")
    available_years = [row['tahun'] for row in cursor.fetchall()]
    
    # Build query based on period type
    if periode == 'bulanan':
        # Laporan per bulan untuk tahun yang dipilih
        cursor.execute('''
            SELECT 
                substr(tanggal, 1, 7) as periode,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) as pemasukan,
                SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as pengeluaran,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) - SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as saldo
            FROM transaksi 
            WHERE substr(tanggal, 1, 4) = ?
            GROUP BY substr(tanggal, 1, 7)
            ORDER BY periode
        ''', (str(tahun),))
    elif periode == 'triwulan':
        # Laporan per triwulan untuk tahun yang dipilih
        cursor.execute('''
            SELECT 
                CASE 
                    WHEN CAST(substr(tanggal, 6, 2) AS INTEGER) <= 3 THEN 'Triwulan I'
                    WHEN CAST(substr(tanggal, 6, 2) AS INTEGER) <= 6 THEN 'Triwulan II'
                    WHEN CAST(substr(tanggal, 6, 2) AS INTEGER) <= 9 THEN 'Triwulan III'
                    ELSE 'Triwulan IV'
                END as periode,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) as pemasukan,
                SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as pengeluaran,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) - SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as saldo
            FROM transaksi 
            WHERE substr(tanggal, 1, 4) = ?
            GROUP BY periode
            ORDER BY MIN(tanggal)
        ''', (str(tahun),))
    else:  # tahunan
        # Laporan per tahun
        cursor.execute('''
            SELECT 
                substr(tanggal, 1, 4) as periode,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) as pemasukan,
                SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as pengeluaran,
                SUM(CASE WHEN jenis = 'masuk' THEN jumlah ELSE 0 END) - SUM(CASE WHEN jenis = 'keluar' THEN jumlah ELSE 0 END) as saldo
            FROM transaksi 
            GROUP BY substr(tanggal, 1, 4)
            ORDER BY periode DESC
        ''')
    
    laporan_data = cursor.fetchall()
    conn.close()
    
    # Calculate totals
    total_pemasukan = sum(row['pemasukan'] or 0 for row in laporan_data)
    total_pengeluaran = sum(row['pengeluaran'] or 0 for row in laporan_data)
    total_saldo = sum(row['saldo'] or 0 for row in laporan_data)
    
    return render_template("laporan_berkala.html",
                          laporan_data=laporan_data,
                          tahun=tahun,
                          bulan=bulan,
                          periode=periode,
                          available_years=available_years,
                          total_pemasukan=total_pemasukan,
                          total_pengeluaran=total_pengeluaran,
                          total_saldo=total_saldo)

# ================= EXPORT CSV =================
@app.route("/export")
@login_required
def export():
    data = get_data()

    if not os.path.exists("exports"):
        os.makedirs("exports")

    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    file_path = f"exports/laporan_{timestamp}.csv"

    with open(file_path, mode="w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Tanggal", "Deskripsi", "Kategori", "Jenis", "Jumlah"])

        # for d in data:
        #     writer.writerow(d[1:])
        for d in data:
            writer.writerow([d['tanggal'], d['deskripsi'], d['kategori'], d['jenis'], d['jumlah']])

    return send_file(file_path, as_attachment=True)

# ================= RUN APP =================
# if __name__ == "__main__":
#     app.run(debug=True, use_reloader=False)

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )