# import os


# class Config:
#     # Konfigurasi RDBMS MySQL (Pertemuan 6 & 7)
#     SQLALCHEMY_DATABASE_URI = os.getenv(
#         'DATABASE_URL',
#         'mysql+pymysql://root:@localhost/db_backend_stikom'
#     )
#     SQLALCHEMY_TRACK_MODIFICATIONS = False
#     # Konfigurasi NoSQL MongoDB (Pertemuan 9)
#     MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
#     MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'db_backend_logs')

# import os
# from datetime import timedelta


# class Config:
#     # Konfigurasi MySQL (Pertemuan 6 & 7)
#     SQLALCHEMY_DATABASE_URI = os.getenv(
#         'DATABASE_URL',
#         'mysql+pymysql://root:@localhost/db_backend_stikom'
#     )
#     SQLALCHEMY_TRACK_MODIFICATIONS = False

#     # Konfigurasi MongoDB (Pertemuan 9)
#     MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
#     MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'db_backend_logs')

#     # Konfigurasi Keamanan JWT (Pertemuan 11) — Wajib minimal 32 karakter pada produksi
#     JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'stikom-bwi-super-secret-jwt-key-2026-min32chars')
#     JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)

import os
from datetime import timedelta
from dotenv import load_dotenv

# Muat variabel dari berkas .env ke environment runtime sebelum kelas Config dibaca
load_dotenv()


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)

    if not SECRET_KEY or not JWT_SECRET_KEY:
        raise RuntimeError(
            "FATAL SECURITY ERROR: SECRET_KEY dan JWT_SECRET_KEY wajib diatur di berkas .env!"
        )

    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MONGO_URI = os.getenv('MONGO_URI')
    MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'db_backend_logs')

    # Parsing aman daftar origin CORS (mengabaikan string kosong)
    raw_origins = os.getenv('ALLOWED_ORIGINS', '')
    ALLOWED_ORIGINS = [
        origin.strip() for origin in raw_origins.split(',') if origin.strip()
    ]