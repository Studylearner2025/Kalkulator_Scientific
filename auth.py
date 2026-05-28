import random  
import re
from flask import Blueprint, request, jsonify, session, render_template, redirect
from flask_login import login_required, current_user, login_user, logout_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Message 
from .models import db, User 
from . import mail 

auth = Blueprint('auth', __name__)

# --- ROUTE UNTUK HALAMAN (GET) ---

@auth.route('/forgot-password', methods=['GET'])
def forgot_password():
    return render_template('forgot_password.html')

@auth.route('/login', methods=['GET'])
def login():
    return render_template('login.html')

@auth.route('/signup', methods=['GET'])
def signup_page():
    return render_template('sign_up.html')


# --- ROUTE LOGOUT ---
@auth.route('/logout')
@login_required
def logout():
    logout_user()  
    return redirect('/login')  


# Menampilkan halaman forgot_password karena alur baru menggunakan multi-step wizard
@auth.route('/reset-password', methods=['GET'])
def reset_password_page():
    return render_template('forgot_password.html')


# --- ROUTE DELETE ACCOUNT ---
@auth.route('/api/delete-account', methods=['POST'])
@login_required  
def delete_account():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"message": "Data tidak valid."}), 400
            
        confirmation = data.get('confirmation')
        user_email = current_user.email 
            
        expected_phrase = f"saya dengan ini akan menghapus {user_email} secara permanen"
        
        if confirmation != expected_phrase:
            return jsonify({"message": "Teks konfirmasi tidak cocok!"}), 400
            
        db.session.delete(current_user)
        db.session.commit()
        
        logout_user() 
        return jsonify({"message": "Akun berhasil dihapus permanen."}), 200

    except Exception as e:
        db.session.rollback()  
        print(f"Error Delete Account: {e}")
        return jsonify({"message": "Terjadi kesalahan internal pada server database."}), 500


# --- ENDPOINT API LOGIN ---
@auth.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    email = data.get('email')
    plain_password = data.get('password') 

    user = User.query.filter_by(email=email).first()

    if user and check_password_hash(user.password, plain_password):
        login_user(user, remember=True)
        return jsonify({"message": "Login berhasil!"}), 200
    
    return jsonify({"message": "Email atau password salah!"}), 400


# --- STEP 1: SIGNUP - KIRIM DATA & GENERATE OTP ---
@auth.route('/api/signup', methods=['POST'])
def api_signup():
    data = request.get_json() or {}
    fullname = data.get('fullname')
    email = data.get('email')
    plain_password = data.get('password') 

    if not fullname or not email or not plain_password:
        return jsonify({"message": "Semua kolom data wajib diisi!"}), 400

    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"message": "Email sudah terdaftar! Silakan gunakan email lain."}), 400

    otp_code = str(random.randint(100000, 999999))

    hashed_password = generate_password_hash(plain_password, method='scrypt')

    session['temp_user'] = {
        'fullname': fullname,
        'email': email,
        'hashed_password': hashed_password, 
        'otp': otp_code
    }

    try:
        msg = Message(
            subject="Kode Verifikasi Pendaftaran Akun",
            recipients=[email]
        )
        # REVISI EMAIL: Menggunakan Background Lembut (#eef2ff) & Garis Putus-putus khas email
        msg.html = f"""
        <div style="font-family: 'Poppins', sans-serif; color: #334155; max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h2 style="color: #0f172a; margin-bottom: 5px;">Verifikasi Akun Anda</h2>
            <p style="font-size: 14px; color: #64748b;">Gunakan kode OTP di bawah ini untuk menyelesaikan pendaftaran:</p>
            <div style="text-align: center; margin: 30px 0;">
                <span style="font-size: 32px; font-weight: 700; letter-spacing: 6px; color: #4f46e5; background-color: #eef2ff; padding: 12px 30px; border-radius: 8px; border: 2px dashed #0f172a; display: inline-block;">
                    {otp_code}
                </span>
            </div>
            <p style="font-size: 12px; color: #94a3b8; margin-top: 20px;">Kode ini bersifat rahasia dan kedaluwarsa dalam 5 menit.</p>
        </div>
        """
        mail.send(msg)
        print(f"DEBUG: Kode OTP untuk {email} berhasil dikirim -> {otp_code}")
        return jsonify({"message": "Kode verifikasi telah dikirim ke email Anda."}), 200

    except Exception as e:
        print(f"ERROR MAIL: {str(e)}")
        return jsonify({"message": "Gagal mengirimkan kode verifikasi. Silakan coba lagi nanti."}), 500


# --- STEP 2: SIGNUP - VERIFIKASI OTP & SIMPAN KE DB ---
@auth.route('/api/verify-signup', methods=['POST'])
def api_verify_signup():
    data = request.get_json() or {}
    user_otp_input = data.get('otp')
    temp_data = session.get('temp_user')

    if not temp_data:
        return jsonify({"message": "Sesi pendaftaran kadaluarsa. Silakan muat ulang halaman."}), 400

    if user_otp_input != temp_data['otp']:
        return jsonify({"message": "Kode OTP salah!"}), 400

    try:
        new_user = User(
            fullname=temp_data['fullname'],
            email=temp_data['email'],
            password=temp_data['hashed_password'] 
        )
        db.session.add(new_user)
        db.session.commit()

        session.pop('temp_user', None)
        return jsonify({"message": "Akun berhasil dibuat! Mengalihkan ke dashboard..."}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"Gagal menyimpan data ke database. Error: {str(e)}"}), 500


# --- STEP 3: FORGOT PASSWORD - CEK EMAIL & KIRIM OTP ---
@auth.route('/api/forgot-password', methods=['POST'])
def api_forgot_password():
    data = request.get_json() or {}
    email = data.get('email')

    if not email:
        return jsonify({"message": "Email wajib diisi!"}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": "Email tidak terdaftar."}), 404

    otp_code = str(random.randint(100000, 999999))

    session['reset_password_data'] = {
        'email': email,
        'otp': otp_code
    }

    try:
        msg = Message(
            subject="Kode Pemulihan Kata Sandi Akun",
            recipients=[email]
        )
        # REVISI EMAIL: Menggunakan Background Lembut (#eef2ff) & Garis Putus-putus khas email
        msg.html = f"""
        <div style="font-family: 'Poppins', sans-serif; color: #334155; max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h2 style="color: #0f172a; margin-bottom: 5px;">Pengaturan Ulang Password</h2>
            <p style="font-size: 14px; color: #64748b; line-height: 1.5;">Kami menerima permintaan pengaturan ulang password. Gunakan kode OTP pemulihan berikut:</p>
            <div style="text-align: center; margin: 30px 0;">
                <span style="font-size: 32px; font-weight: 700; letter-spacing: 6px; color: #4f46e5; background-color: #eef2ff; padding: 12px 30px; border-radius: 8px; border: 2px dashed #0f172a; display: inline-block;">
                    {otp_code}
                </span>
            </div>
        </div>
        """
        mail.send(msg)
        return jsonify({"message": "Kode OTP pemulihan password telah dikirim ke email."}), 200
    except Exception as e:
        return jsonify({"message": "Gagal mengirim email OTP."}), 500


# --- STEP 3.5: FORGOT PASSWORD - VERIFIKASI OTP ---
@auth.route('/api/verify-reset-otp', methods=['POST'])
def api_verify_reset_otp():
    data = request.get_json() or {}
    otp_input = data.get('otp')
    reset_data = session.get('reset_password_data')
    
    if not reset_data:
        return jsonify({"message": "Sesi pemulihan kedaluwarsa."}), 400
        
    if reset_data['otp'] != otp_input:
        return jsonify({"message": "Kode OTP salah!"}), 400
        
    return jsonify({"message": "Kode OTP sesuai! Silakan masukkan password baru Anda."}), 200


# --- STEP 4: FORGOT PASSWORD - UPDATE PASSWORD BARU ---
@auth.route('/api/reset-password', methods=['POST'])
def api_reset_password():
    data = request.get_json() or {}
    otp_input = data.get('otp')
    new_plain_password = data.get('password') 

    reset_data = session.get('reset_password_data')
    if not reset_data:
        return jsonify({"message": "Sesi pemulihan kedaluwarsa."}), 400

    if reset_data['otp'] != otp_input:
        return jsonify({"message": "Kode OTP pemulihan salah!"}), 400

    user = User.query.filter_by(email=reset_data['email']).first()
    if not user:
        return jsonify({"message": "Pengguna tidak ditemukan."}), 404

    try:
        user.password = generate_password_hash(new_plain_password, method='scrypt')
        db.session.commit()

        session.pop('reset_password_data', None)
        return jsonify({"message": "Password Anda berhasil diperbarui!"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Gagal menyimpan password baru."}), 500


# --- FUNGSI UPDATE PROFILE ---
@auth.route('/api/update-profile', methods=['POST'])  
@login_required
def update_profile():
    data = request.get_json()
    new_username = data.get('username')
    current_plain_password = data.get('currentPassword') 
    new_plain_password = data.get('newPassword')         

    if not new_username:
        return jsonify({"message": "Username tidak boleh kosong!"}), 400

    current_user.fullname = new_username

    if current_plain_password and new_plain_password:
        if not check_password_hash(current_user.password, current_plain_password):
            return jsonify({"message": "Password saat ini salah!"}), 400

        password_regex = r"^(?=.*[a-zA-Z])(?=.*\d)(?=.*[^a-zA-Z0-9]).{8,}$"
        if not re.match(password_regex, new_plain_password):
            return jsonify({"message": "Format password baru tidak memenuhi syarat!"}), 400

        current_user.password = generate_password_hash(new_plain_password, method='scrypt')

    try:
        db.session.commit()
        return jsonify({"message": "Profil berhasil diperbarui!"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Gagal menyimpan perubahan ke database."}), 500