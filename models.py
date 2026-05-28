from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False) # Simpan Hash, bukan teks asli
    otp_code = db.Column(db.String(10)) # Cukup tulis 1 kali
    otp_expiry = db.Column(db.DateTime) # Cukup tulis 1 kali