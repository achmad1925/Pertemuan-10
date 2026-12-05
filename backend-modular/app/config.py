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

import os
from datetime import timedelta


class Config:
    # Konfigurasi MySQL (Pertemuan 6 & 7)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'mysql+pymysql://root:@localhost/db_backend_stikom'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Konfigurasi MongoDB (Pertemuan 9)
    MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
    MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'db_backend_logs')

    # Konfigurasi Keamanan JWT (Pertemuan 11) — Wajib minimal 32 karakter pada produksi
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'stikom-bwi-super-secret-jwt-key-2026-min32chars')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)