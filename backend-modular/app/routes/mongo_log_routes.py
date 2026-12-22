from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.routes.auth_jwt_routes import role_required
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId
from bson.errors import InvalidId
from app.config import Config
from flasgger import swag_from
import datetime
import os

mongo_bp = Blueprint("mongo_logs", __name__, url_prefix="/api/v1/logs")
# Inisialisasi koneksi MongoDB dari konfigurasi terpusat
client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[Config.MONGO_DB_NAME]
log_collection = db["activity_logs"]


def _read_file_audit_logs():
    log_path = "logs/app_error.log"
    if not os.path.exists(log_path):
        return []
    entries = []
    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if "[AUDIT]" in line:
                entries.append({"source": "file_log", "entry": line.strip()})
    return list(reversed(entries[-20:]))


# 1. READ ALL: Menampilkan maksimal 20 dokumen log terbaru
@mongo_bp.route("", methods=["GET"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MongoDB Logs'],
    'summary': 'Mengambil 20 log aktivitas terbaru (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'responses': {
        200: {
            'description': 'Log berhasil diambil (MongoDB, fallback ke file log bila gagal)',
            'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                'status': {'type': 'string', 'example': 'success'},
                'source': {'type': 'string', 'example': 'mongodb'},
                'total': {'type': 'integer', 'example': 3},
                'data': {'type': 'array', 'items': {'type': 'object'}}
            }}}}
        },
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'}
    }
})
def get_all_logs():
    try:
        logs = list(log_collection.find().sort("timestamp", -1).limit(20))
        for log in logs:
            log["_id"] = str(log["_id"])
        return (
            jsonify(
                {
                    "status": "success",
                    "source": "mongodb",
                    "total": len(logs),
                    "data": logs,
                }
            ),
            200,
        )
    except PyMongoError:
        file_logs = _read_file_audit_logs()
        return (
            jsonify(
                {
                    "status": "success",
                    "source": "logs/app_error.log (fallback)",
                    "total": len(file_logs),
                    "data": file_logs,
                }
            ),
            200,
        )


# 2. READ ONE: Mengambil detail satu dokumen log berdasarkan ObjectId
@mongo_bp.route("/<string:log_id>", methods=["GET"])
@jwt_required()
@swag_from({
    'tags': ['MongoDB Logs'],
    'summary': 'Mengambil satu dokumen log berdasarkan ObjectId',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'log_id', 'in': 'path', 'required': True,
        'schema': {'type': 'string'}, 'description': 'ObjectId MongoDB (24 karakter hex)'
    }],
    'responses': {
        200: {'description': 'Dokumen log ditemukan'},
        400: {'description': 'Format ObjectId tidak valid'},
        401: {'description': 'Token JWT diperlukan'},
        404: {'description': 'Dokumen log tidak ditemukan'}
    }
})
def get_log_by_id(log_id):
    try:
        log = log_collection.find_one({"_id": ObjectId(log_id)})
        if not log:
            return (
                jsonify({"status": "fail", "message": "Dokumen log tidak ditemukan"}),
                404,
            )
        log["_id"] = str(log["_id"])
        return jsonify({"status": "success", "data": log}), 200
    except InvalidId:
        return (
            jsonify(
                {
                    "status": "fail",
                    "message": "Format ObjectId tidak valid (harus 24 karakter hex)",
                }
            ),
            400,
        )


# 3. CREATE: Menyimpan dokumen baru dengan struktur embedded metadata dinamis
@mongo_bp.route("", methods=["POST"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MongoDB Logs'],
    'summary': 'Menyimpan dokumen log baru (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'requestBody': {
        'required': True,
        'content': {'application/json': {'schema': {
            'type': 'object',
            'required': ['action', 'user_id'],
            'properties': {
                'user_id': {'type': 'integer', 'example': 1},
                'action': {'type': 'string', 'example': 'CREATE_PRODUCT'},
                'metadata': {'type': 'object', 'example': {'product_id': 3, 'ip': '127.0.0.1'}}
            }
        }}}
    },
    'responses': {
        201: {'description': 'Log aktivitas tersimpan'},
        400: {'description': "Field 'action' dan 'user_id' wajib diisi"},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'},
        500: {'description': 'Gagal menyimpan dokumen'}
    }
})
def create_log():
    data = request.get_json() if request.is_json else None
    if not data or not data.get("action") or not data.get("user_id"):
        return (
            jsonify(
                {
                    "status": "fail",
                    "message": "Field 'action' dan 'user_id' wajib diisi",
                }
            ),
            400,
        )

    log_document = {
        "user_id": data["user_id"],
        "action": data["action"],
        "metadata": data.get("metadata", {}),  # Embedded Document fleksibel
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    try:
        result = log_collection.insert_one(log_document)
        log_document["_id"] = str(result.inserted_id)
        return (
            jsonify(
                {
                    "status": "success",
                    "message": "Log aktivitas tersimpan",
                    "data": log_document,
                }
            ),
            201,
        )
    except PyMongoError as e:
        return (
            jsonify(
                {"status": "error", "message": f"Gagal menyimpan dokumen: {str(e)}"}
            ),
            500,
        )


# 4. UPDATE: Memperbarui field tertentu pada dokumen menggunakan operator $set
@mongo_bp.route("/<string:log_id>", methods=["PUT"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MongoDB Logs'],
    'summary': 'Memperbarui field dokumen log dengan $set (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'log_id', 'in': 'path', 'required': True,
        'schema': {'type': 'string'}, 'description': 'ObjectId MongoDB'
    }],
    'requestBody': {
        'required': True,
        'content': {'application/json': {'schema': {
            'type': 'object',
            'properties': {
                'action': {'type': 'string', 'example': 'UPDATE_PRODUCT'},
                'metadata': {'type': 'object', 'example': {'field': 'price'}}
            }
        }}}
    },
    'responses': {
        200: {'description': 'Dokumen log berhasil diperbarui'},
        400: {'description': 'Body kosong / tidak ada field valid / ObjectId salah'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'},
        404: {'description': 'Dokumen log tidak ditemukan'}
    }
})
def update_log(log_id):
    data = request.get_json() if request.is_json else None
    if not data:
        return (
            jsonify(
                {"status": "fail", "message": "Request body JSON tidak boleh kosong"}
            ),
            400,
        )

    update_fields = {}
    if "action" in data:
        update_fields["action"] = data["action"]
    if "metadata" in data:
        update_fields["metadata"] = data["metadata"]
    if not update_fields:
        return (
            jsonify(
                {"status": "fail", "message": "Tidak ada field valid untuk diperbarui"}
            ),
            400,
        )

    update_fields["updated_at"] = datetime.datetime.now(
        datetime.timezone.utc
    ).isoformat()

    try:
        res = log_collection.update_one(
            {"_id": ObjectId(log_id)}, {"$set": update_fields}
        )
        if res.matched_count == 0:
            return (
                jsonify({"status": "fail", "message": "Dokumen log tidak ditemukan"}),
                404,
            )
        return (
            jsonify(
                {"status": "success", "message": "Dokumen log berhasil diperbarui"}
            ),
            200,
        )
    except InvalidId:
        return (
            jsonify({"status": "fail", "message": "Format ObjectId tidak valid"}),
            400,
        )


# 5. DELETE: Menghapus dokumen berdasarkan ObjectId
@mongo_bp.route("/<string:log_id>", methods=["DELETE"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MongoDB Logs'],
    'summary': 'Menghapus dokumen log berdasarkan ObjectId (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'log_id', 'in': 'path', 'required': True,
        'schema': {'type': 'string'}, 'description': 'ObjectId MongoDB'
    }],
    'responses': {
        200: {'description': 'Dokumen log berhasil dihapus'},
        400: {'description': 'Format ObjectId tidak valid'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'},
        404: {'description': 'Dokumen log tidak ditemukan'}
    }
})
def delete_log(log_id):
    try:
        res = log_collection.delete_one({"_id": ObjectId(log_id)})
        if res.deleted_count == 0:
            return (
                jsonify({"status": "fail", "message": "Dokumen log tidak ditemukan"}),
                404,
            )
        return (
            jsonify({"status": "success", "message": "Dokumen log berhasil dihapus"}),
            200,
        )
    except InvalidId:
        return (
            jsonify({"status": "fail", "message": "Format ObjectId tidak valid"}),
            400,
        )
