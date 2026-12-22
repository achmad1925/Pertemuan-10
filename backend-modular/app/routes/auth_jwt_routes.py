# from flask import Blueprint, request, jsonify
# from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
# from marshmallow import ValidationError
# from sqlalchemy.exc import SQLAlchemyError
# from functools import wraps
# from app.models.user_model import db, User
# from app.schemas.user_schema import UserRegisterSchema, UserLoginSchema

# auth_bp = Blueprint('auth_jwt', __name__, url_prefix='/api/v1/auth')
# register_schema = UserRegisterSchema()
# login_schema = UserLoginSchema()


# # Custom Decorator Multi-Role: Role-Based Access Control (RBAC)
# def role_required(*allowed_roles):
#     def decorator(fn):
#         @wraps(fn)
#         def wrapper(*args, **kwargs):
#             claims = get_jwt()
#             user_role = claims.get("role")
#             if user_role not in allowed_roles:
#                 return jsonify({
#                     "status": "fail",
#                     "code": 403,
#                     "message": f"Akses ditolak: Memerlukan hak akses {list(allowed_roles)}"
#                 }), 403
#             return fn(*args, **kwargs)
#         return wrapper
#     return decorator


# # 1. REGISTER: Pendaftaran Akun Baru ke MySQL dengan Validasi Marshmallow
# @auth_bp.route('/register', methods=['POST'])
# def register():
#     raw_data = request.get_json(silent=True)
#     if not raw_data:
#         return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
#     try:
#         valid_data = register_schema.load(raw_data)
#     except ValidationError as err:
#         return jsonify({"status": "fail", "message": "Validasi gagal", "errors": err.messages}), 422

#     # Cek duplikasi username atau email
#     if User.query.filter((User.username == valid_data['username']) | (User.email == valid_data['email'])).first():
#         return jsonify({"status": "fail", "message": "Username atau email sudah terdaftar"}), 409

#     try:
#         new_user = User(
#             username=valid_data['username'],
#             email=valid_data['email'],
#             role=valid_data['role']
#         )
#         new_user.set_password(valid_data['password'])  # Hashing kriptografi satu arah
#         db.session.add(new_user)
#         db.session.commit()
#         return jsonify({
#             "status": "success",
#             "message": "Registrasi akun berhasil",
#             "data": new_user.to_dict()
#         }), 201
#     except SQLAlchemyError as e:
#         db.session.rollback()
#         return jsonify({"status": "error", "message": f"Gagal menyimpan akun: {str(e)}"}), 500


# # 2. LOGIN: Verifikasi Kredensial & Penerbitan JWT Bearer Token
# @auth_bp.route('/login', methods=['POST'])
# def login():
#     raw_data = request.get_json(silent=True)
#     if not raw_data:
#         return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
#     try:
#         valid_data = login_schema.load(raw_data)
#     except ValidationError as err:
#         return jsonify({"status": "fail", "message": "Validasi login gagal", "errors": err.messages}), 422

#     user = User.query.filter_by(username=valid_data['username']).first()
#     if not user or not user.check_password(valid_data['password']):
#         return jsonify({"status": "fail", "message": "Kredensial username atau password salah"}), 401

#     # Sematkan klaim peran (role) dan username ke dalam Payload JWT
#     additional_claims = {"username": user.username, "role": user.role}
#     access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)
#     return jsonify({
#         "status": "success",
#         "message": "Login berhasil",
#         "access_token": access_token,
#         "token_type": "Bearer",
#         "user": user.to_dict()
#     }), 200


# # 3. PROFILE: Endpoint Terproteksi untuk Semua Pengguna Terautentikasi (User & Admin)
# @auth_bp.route('/profile', methods=['GET'])
# @jwt_required()
# def user_profile():
#     user_id = get_jwt_identity()
#     claims = get_jwt()
#     return jsonify({
#         "status": "success",
#         "data": {
#             "user_id": user_id,
#             "username": claims.get("username"),
#             "role": claims.get("role")
#         }
#     }), 200


# # 4. ADMIN PANEL: Endpoint Terproteksi Khusus Role 'admin'
# @auth_bp.route('/admin-only', methods=['GET'])
# @jwt_required()
# @role_required('admin')
# def admin_dashboard():
#     return jsonify({
#         "status": "success",
#         "message": "Selamat datang di Panel Kontrol Administrator"
#     }), 200

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from app.extensions import limiter
from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from functools import wraps
from app.models.user_model import db, User
from app.schemas.user_schema import UserRegisterSchema, UserLoginSchema
from app.utils.audit_logger import log_auth_activity
from flasgger import swag_from

auth_bp = Blueprint('auth_jwt', __name__, url_prefix='/api/v1/auth')
register_schema = UserRegisterSchema()
login_schema = UserLoginSchema()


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


@auth_bp.route('/register', methods=['POST'])
@swag_from({
    'tags': ['Authentication'],
    'summary': 'Mendaftarkan akun baru (Register)',
    'description': 'Membuat akun baru di MySQL. Password di-hash, role hanya "user" atau "admin".',
    'requestBody': {
        'required': True,
        'content': {
            'application/json': {
                'schema': {
                    'type': 'object',
                    'required': ['username', 'email', 'password'],
                    'properties': {
                        'username': {'type': 'string', 'minLength': 4, 'maxLength': 30, 'example': 'dimas_admin'},
                        'email': {'type': 'string', 'format': 'email', 'example': 'dimas@stikom.ac.id'},
                        'password': {'type': 'string', 'format': 'password', 'minLength': 8, 'example': 'rahasia123'},
                        'role': {'type': 'string', 'enum': ['user', 'admin'], 'default': 'user', 'example': 'admin'}
                    }
                }
            }
        }
    },
    'responses': {
        201: {
            'description': 'Registrasi akun berhasil',
            'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                'status': {'type': 'string', 'example': 'success'},
                'message': {'type': 'string', 'example': 'Registrasi akun berhasil'},
                'data': {'type': 'object', 'properties': {
                    'id': {'type': 'integer', 'example': 1},
                    'username': {'type': 'string', 'example': 'dimas_admin'},
                    'email': {'type': 'string', 'example': 'dimas@stikom.ac.id'},
                    'role': {'type': 'string', 'example': 'admin'}
                }}
            }}}}
        },
        400: {'description': 'Request body bukan JSON'},
        409: {'description': 'Username atau email sudah terdaftar'},
        422: {'description': 'Validasi Marshmallow gagal'}
    }
})
def register():
    raw_data = request.get_json(silent=True)
    if not raw_data:
        return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
    try:
        valid_data = register_schema.load(raw_data)
    except ValidationError as err:
        return jsonify({"status": "fail", "message": "Validasi gagal", "errors": err.messages}), 422

    if User.query.filter((User.username == valid_data['username']) | (User.email == valid_data['email'])).first():
        return jsonify({"status": "fail", "message": "Username atau email sudah terdaftar"}), 409

    try:
        new_user = User(
            username=valid_data['username'],
            email=valid_data['email'],
            role=valid_data['role']
        )
        new_user.set_password(valid_data['password'])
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


@auth_bp.route('/login', methods=['POST'])
@limiter.limit("5 per minute") # Maksimal 5 kali percobaan login per menit per alamat IP
@swag_from({
    'tags': ['Authentication'],
    'summary': 'Login & penerbitan JWT Bearer Token',
    'description': 'Isi salah satu: email ATAU username, plus password. Batas 5 percobaan/menit (429).',
    'requestBody': {
        'required': True,
        'content': {
            'application/json': {
                'schema': {
                    'type': 'object',
                    'required': ['password'],
                    'properties': {
                        'email': {'type': 'string', 'format': 'email', 'example': 'dimas@stikom.ac.id'},
                        'username': {'type': 'string', 'example': 'dimas_admin'},
                        'password': {'type': 'string', 'format': 'password', 'example': 'rahasia123'}
                    }
                }
            }
        }
    },
    'responses': {
        200: {
            'description': 'Login berhasil, token diterbitkan',
            'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                'status': {'type': 'string', 'example': 'success'},
                'access_token': {'type': 'string', 'example': 'eyJhbGciOiJIUzI1NiIs...'},
                'token_type': {'type': 'string', 'example': 'Bearer'},
                'user': {'type': 'object'}
            }}}}
        },
        400: {'description': 'Request body bukan JSON'},
        401: {'description': 'Email/username atau password salah'},
        422: {'description': 'Validasi login gagal'},
        429: {'description': 'Terlalu banyak percobaan login'}
    }
})
def login():
    raw_data = request.get_json(silent=True)
    if not raw_data:
        log_auth_activity(action="LOGIN_FAILED", username="unknown", status="FAILED", details="Request body bukan JSON")
        return jsonify({"status": "fail", "message": "Request body harus berformat JSON"}), 400
    try:
        valid_data = login_schema.load(raw_data)
    except ValidationError as err:
        log_auth_activity(action="LOGIN_FAILED", username=str(raw_data.get("email") or raw_data.get("username", "unknown")), status="FAILED", details=f"Validasi gagal: {err.messages}")
        return jsonify({"status": "fail", "message": "Validasi login gagal", "errors": err.messages}), 422

    email_input = valid_data.get('email')
    username_input = valid_data.get('username')

    if not email_input and not username_input:
        return jsonify({"status": "fail", "message": "Email atau username wajib diisi"}), 422

    if email_input:
        user = User.query.filter_by(email=email_input).first()
        identifier = email_input
    else:
        user = User.query.filter_by(username=username_input).first()
        identifier = username_input

    if not user or not user.check_password(valid_data['password']):
        log_auth_activity(
            action="LOGIN_FAILED",
            username=identifier,
            status="FAILED",
            user_id=user.id if user else None,
            details="Kredensial email/username atau password salah"
        )
        return jsonify({"status": "fail", "message": "Email atau password salah"}), 401

    log_auth_activity(
        action="LOGIN_SUCCESS",
        username=user.username,
        status="SUCCESS",
        user_id=user.id,
        details=f"Login berhasil ({user.email}) dengan role '{user.role}'"
    )

    additional_claims = {"username": user.username, "email": user.email, "role": user.role}
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)
    return jsonify({
        "status": "success",
        "message": "Login berhasil",
        "access_token": access_token,
        "token_type": "Bearer",
        "user": user.to_dict()
    }), 200


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
@role_required('user', 'admin')
@swag_from({
    'tags': ['Authentication'],
    'summary': 'Mengambil profil pengguna terautentikasi',
    'description': 'Endpoint contoh berproteksi JWT — gunakan tombol Authorize untuk menguji.',
    'security': [{'BearerAuth': []}],
    'responses': {
        200: {
            'description': 'Profil pengguna berhasil diambil',
            'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                'status': {'type': 'string', 'example': 'success'},
                'data': {'type': 'object', 'properties': {
                    'user_id': {'type': 'string', 'example': '1'},
                    'username': {'type': 'string', 'example': 'dimas_admin'},
                    'email': {'type': 'string', 'example': 'dimas@stikom.ac.id'},
                    'role': {'type': 'string', 'example': 'admin'}
                }}
            }}}}
        },
        401: {'description': 'Token JWT tidak dikirim, tidak valid, atau kedaluwarsa'},
        403: {'description': 'Role tidak diizinkan'}
    }
})
def user_profile():
    user_id = get_jwt_identity()
    claims = get_jwt()
    return jsonify({
        "status": "success",
        "data": {
            "user_id": user_id,
            "username": claims.get("username"),
            "email": claims.get("email"),
            "role": claims.get("role")
        }
    }), 200
