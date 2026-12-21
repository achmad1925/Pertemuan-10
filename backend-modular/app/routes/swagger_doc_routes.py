from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from flasgger import swag_from
from app.routes.auth_jwt_routes import role_required

doc_bp = Blueprint('swagger_doc', __name__, url_prefix='/api/v1/catalog')

# Penyimpanan sementara untuk simulasi katalog terintegrasi Swagger UI
CATALOG_ITEMS = [
    {"id": 1, "name": "Monitor 4K UHD 27 Inch", "category": "Monitor", "price": 4500000},
    {"id": 2, "name": "Keyboard Mechanical RGB", "category": "Aksesoris", "price": 750000}
]


# 1. GET ALL + QUERY FILTER (Publik — Tanpa Kunci JWT)
@doc_bp.route('/products', methods=['GET'])
@swag_from({
    'tags': ['Catalog Products'],
    'summary': 'Mengambil daftar seluruh produk katalog',
    'description': (
        'Menampilkan daftar produk dengan dukungan parameter query opsional '
        'berdasarkan kategori.'
    ),
    'parameters': [
        {
            'name': 'category',
            'in': 'query',
            'required': False,
            'schema': {'type': 'string'},
            'description': 'Nama kategori untuk memfilter produk (case-insensitive)'
        }
    ],
    'responses': {
        200: {
            'description': 'Koleksi produk berhasil diambil',
            'content': {
                'application/json': {
                    'schema': {
                        'type': 'object',
                        'properties': {
                            'status': {'type': 'string', 'example': 'success'},
                            'total': {'type': 'integer', 'example': 2},
                            'data': {
                                'type': 'array',
                                'items': {
                                    'type': 'object',
                                    'properties': {
                                        'id': {'type': 'integer', 'example': 1},
                                        'name': {
                                            'type': 'string',
                                            'example': 'Monitor 4K UHD 27 Inch'
                                        },
                                        'category': {
                                            'type': 'string',
                                            'example': 'Monitor'
                                        },
                                        'price': {'type': 'number', 'example': 4500000}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
})
def get_catalog_products():
    category = request.args.get('category', '').strip().lower()
    if category:
        filtered = [item for item in CATALOG_ITEMS if item['category'].lower() == category]
        return jsonify({"status": "success", "total": len(filtered), "data": filtered}), 200
    return jsonify({"status": "success", "total": len(CATALOG_ITEMS), "data": CATALOG_ITEMS}), 200


# 2. POST CREATE PRODUCT (Terproteksi JWT Bearer Token + Role Admin)
@doc_bp.route('/products', methods=['POST'])
@jwt_required()
@role_required('admin')
@swag_from({
    'tags': ['Catalog Products'],
    'summary': 'Menambahkan produk baru ke katalog (Khusus Admin)',
    'description': 'Memerlukan header Authorization Bearer Token dengan peran admin.',
    'security': [{'BearerAuth': []}],
    'requestBody': {
        'required': True,
        'content': {
            'application/json': {
                'schema': {
                    'type': 'object',
                    'required': ['name', 'category', 'price'],
                    'properties': {
                        'name': {'type': 'string', 'example': 'SSD NVMe Gen4 1TB'},
                        'category': {'type': 'string', 'example': 'Penyimpanan'},
                        'price': {'type': 'number', 'example': 1350000}
                    }
                }
            }
        }
    },
    'responses': {
        201: {'description': 'Produk berhasil ditambahkan ke katalog'},
        400: {'description': 'Payload JSON tidak lengkap'},
        401: {'description': 'Token JWT tidak dikirim atau tidak valid'},
        403: {'description': 'Akses ditolak: Bukan role admin'}
    }
})
def create_catalog_product():
    data = request.get_json(silent=True)
    if not data or not data.get('name') or not data.get('category') or data.get('price') is None:
        return jsonify({
            "status": "fail",
            "message": "Field name, category, dan price wajib diisi"
        }), 400

    new_item = {
        "id": len(CATALOG_ITEMS) + 1,
        "name": data['name'],
        "category": data['category'],
        "price": float(data['price'])
    }
    CATALOG_ITEMS.append(new_item)
    return jsonify({
        "status": "success",
        "message": "Produk katalog ditambahkan",
        "data": new_item
    }), 201


# 3. DELETE PRODUCT BY PATH ID (Terproteksi JWT Bearer Token + Role Admin)
@doc_bp.route('/products/<int:product_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
@swag_from({
    'tags': ['Catalog Products'],
    'summary': 'Menghapus produk katalog berdasarkan ID (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'parameters': [
        {
            'name': 'product_id',
            'in': 'path',
            'required': True,
            'schema': {'type': 'integer'},
            'description': 'ID numerik produk yang akan dihapus'
        }
    ],
    'responses': {
        200: {'description': 'Produk berhasil dihapus'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak (bukan admin)'},
        404: {'description': 'Produk dengan ID tersebut tidak ditemukan'}
    }
})
def delete_catalog_product(product_id):
    global CATALOG_ITEMS
    target = next((item for item in CATALOG_ITEMS if item['id'] == product_id), None)
    if not target:
        return jsonify({"status": "fail", "message": "Produk tidak ditemukan"}), 404

    CATALOG_ITEMS = [item for item in CATALOG_ITEMS if item['id'] != product_id]
    return jsonify({
        "status": "success",
        "message": f"Produk ID {product_id} berhasil dihapus"
    }), 200