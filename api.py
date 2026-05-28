# Di dalam api.py
from flask import Blueprint, jsonify

api = Blueprint('api', __name__)

@api.route('/get-data-user')
def get_data():
    # Mengembalikan data JSON, inilah yang disebut API sesungguhnya
    return jsonify({"nama": "Budi", "status": "Aktif"})