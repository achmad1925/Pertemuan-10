import datetime
import logging
from flask import request
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from app.config import Config

logger = logging.getLogger("audit_auth")

client = MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=2000)
db = client[Config.MONGO_DB_NAME]
log_collection = db["activity_logs"]


def log_auth_activity(action, username, status, user_id=None, details=None):
    ip_addr = request.remote_addr if request else "unknown"
    user_agent = request.headers.get("User-Agent", "unknown") if request else "unknown"
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

    log_doc = {
        "user_id": user_id if user_id is not None else "anonymous",
        "username": username,
        "action": action,
        "status": status,
        "metadata": {
            "ip_address": ip_addr,
            "user_agent": user_agent,
            "details": details or ""
        },
        "timestamp": timestamp
    }

    # Simpan ke file logs/app_error.log (tetap tercatat meskipun MongoDB mati)
    logger.info(
        f"[AUDIT] action={action} status={status} user={username} "
        f"user_id={user_id} ip={ip_addr} details='{details or ''}'"
    )

    # Simpan ke koleksi MongoDB activity_logs
    try:
        log_collection.insert_one(log_doc)
    except PyMongoError as e:
        logger.warning(f"MongoDB tidak aktif, audit log hanya tersimpan ke file: {e}")