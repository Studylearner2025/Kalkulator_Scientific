from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

views = Blueprint('views', __name__)

@views.route('/')
def home():
    # Mengalihkan halaman utama langsung ke halaman login di auth.py
    return redirect(url_for('auth.login'))

@views.route('/dashboard')
@login_required  # Mengunci halaman, wajib lolos verifikasi OTP / Login
def dashboard():
    # Mengirimkan data user yang sedang aktif ke file dashboard.html
    return render_template(
        "dashboard.html", 
        # Ubah current_user.username menjadi current_user.fullname
        username=current_user.fullname,
        email=current_user.email
    )  # <-- Sudah ditambahkan kurung tutup di sini