from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from functools import wraps
from app.models.user_model import db, User
from app.schemas.user_schema import UserRegisterSchema, UserLoginSchema

auth_bp = Blueprint('auth_jwt', __name__, url_prefix='/api/v1/auth')
register_schema = UserRegisterSchema()
login_schema = UserLoginSchema()


# Custom Decorator Multi-Role: Role-Based Access Control (RBAC)
def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role")
            if user_role not in allowed_roles:
                return jsonify({
                    "status": "fail",
                    "code": 403,
                    "message": f"Akses ditolak: Memerlukan hak akses {list(allowed_roles)}"
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# 1. REGISTER: Pendaftaran Akun Baru ke MySQL dengan Validasi Marshmallow
@auth_bp.route('/register', methods=['POST'])
def register():
    raw_data = request.get_json(silent=True)
    if not raw_data:
        return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
    try:
        valid_data = register_schema.load(raw_data)
    except ValidationError as err:
        return jsonify({"status": "fail", "message": "Validasi gagal", "errors": err.messages}), 422

    # Cek duplikasi username atau email
    if User.query.filter((User.username == valid_data['username']) | (User.email == valid_data['email'])).first():
        return jsonify({"status": "fail", "message": "Username atau email sudah terdaftar"}), 409

    try:
        new_user = User(
            username=valid_data['username'],
            email=valid_data['email'],
            role=valid_data['role']
        )
        new_user.set_password(valid_data['password'])  # Hashing kriptografi satu arah
        db.session.add(new_user)
        db.session.commit()
        return jsonify({
            "status": "success",
            "message": "Registrasi akun berhasil",
            "data": new_user.to_dict()
        }), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": f"Gagal menyimpan akun: {str(e)}"}), 500


# 2. LOGIN: Verifikasi Kredensial & Penerbitan JWT Bearer Token
@auth_bp.route('/login', methods=['POST'])
def login():
    raw_data = request.get_json(silent=True)
    if not raw_data:
        return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
    try:
        valid_data = login_schema.load(raw_data)
    except ValidationError as err:
        return jsonify({"status": "fail", "message": "Validasi login gagal", "errors": err.messages}), 422

    user = User.query.filter_by(username=valid_data['username']).first()
    if not user or not user.check_password(valid_data['password']):
        return jsonify({"status": "fail", "message": "Kredensial username atau password salah"}), 401

    # Sematkan klaim peran (role) dan username ke dalam Payload JWT
    additional_claims = {"username": user.username, "role": user.role}
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)
    return jsonify({
        "status": "success",
        "message": "Login berhasil",
        "access_token": access_token,
        "token_type": "Bearer",
        "user": user.to_dict()
    }), 200


# 3. PROFILE: Endpoint Terproteksi untuk Semua Pengguna Terautentikasi (User & Admin)
@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def user_profile():
    user_id = get_jwt_identity()
    claims = get_jwt()
    return jsonify({
        "status": "success",
        "data": {
            "user_id": user_id,
            "username": claims.get("username"),
            "role": claims.get("role")
        }
    }), 200


# 4. ADMIN PANEL: Endpoint Terproteksi Khusus Role 'admin'
@auth_bp.route('/admin-only', methods=['GET'])
@jwt_required()
@role_required('admin')
def admin_dashboard():
    return jsonify({
        "status": "success",
        "message": "Selamat datang di Panel Kontrol Administrator"
    }), 200