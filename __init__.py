import os
from flask import Flask  # <-- PERBAIKAN: Hapus ', app' karena salah import
from .models import db, User
from flask_login import LoginManager
from flask_mail import Mail 
from dotenv import load_dotenv  # <-- PERBAIKAN: Wajib import load_dotenv

# <-- PERBAIKAN: Muat file .env di sini agar os.getenv() tidak bernilai None
load_dotenv()

# Inisialisasi Mail di luar fungsi agar bisa diimpor oleh auth.py atau file lain
mail = Mail()

def create_app():
    app = Flask(__name__)
    
    # PERBAIKAN: Ambil langsung dari .env agar sinkron dan aman saat di-publish
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'kunci-rahasia-XI-1')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
    
    # ==================== PERBAIKAN KONFIGURASI SMTP GMAIL ====================
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587                          # Port TLS Resmi
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USE_SSL'] = False
    
    # PERBAIKAN: Menggunakan os.getenv agar membaca data dari file .env Anda
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')  
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')  
    
    # PERBAIKAN: Sekarang os.getenv di bawah ini aman dan terisi otomatis
    app.config['MAIL_DEFAULT_SENDER'] = ('Sistem Verifikasi Kalkulator Scientific XI-1', os.getenv('MAIL_USERNAME'))
    # =========================================================================

    # Inisialisasi Database dan Mail ke Aplikasi
    db.init_app(app)
    mail.init_app(app) 

    # Inisialisasi LoginManager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login' 
    login_manager.init_app(app) 

    # Registrasi Blueprint
    from .views import views
    from .auth import auth
    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')

    # Jalankan fungsi pembuatan tabel langsung dengan app_context
    with app.app_context():
        db.create_all()
        print('Pemeriksaan struktur tabel di PostgreSQL selesai!')

    # User Loader untuk Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    return app