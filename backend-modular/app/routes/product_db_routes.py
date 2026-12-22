from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from app.routes.auth_jwt_routes import role_required
from app.models.product_model import Product, db
from flasgger import swag_from

product_db_bp = Blueprint("product_db", __name__, url_prefix="/api/v1/db/products")


# 1. READ: Ambil Semua Produk
@product_db_bp.route("", methods=["GET"])
@jwt_required()
@role_required("user", "admin")
@swag_from({
    'tags': ['MySQL Products'],
    'summary': 'Mengambil seluruh produk dari MySQL',
    'security': [{'BearerAuth': []}],
    'responses': {
        200: {
            'description': 'Daftar produk berhasil diambil',
            'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                'status': {'type': 'string', 'example': 'success'},
                'data': {'type': 'array', 'items': {'type': 'object', 'properties': {
                    'id': {'type': 'integer', 'example': 1},
                    'name': {'type': 'string', 'example': 'Kursi Gaming Ergonomis'},
                    'price': {'type': 'number', 'example': 1250000},
                    'stock': {'type': 'integer', 'example': 10}
                }}}
            }}}}
        },
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Role tidak diizinkan'}
    }
})
def get_all_products():
    items = Product.query.all()

    return (
        jsonify({"status": "success", "data": [item.to_dict() for item in items]}),
        200,
    )


# 2. READ BY ID: Ambil Detail Produk
@product_db_bp.route("/<int:product_id>", methods=["GET"])
@jwt_required()
@role_required("user", "admin")
@swag_from({
    'tags': ['MySQL Products'],
    'summary': 'Mengambil detail produk berdasarkan ID',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'product_id', 'in': 'path', 'required': True,
        'schema': {'type': 'integer'}, 'description': 'ID produk'
    }],
    'responses': {
        200: {'description': 'Produk ditemukan',
              'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                  'status': {'type': 'string', 'example': 'success'},
                  'data': {'type': 'object', 'properties': {
                      'id': {'type': 'integer', 'example': 1},
                      'name': {'type': 'string', 'example': 'Kursi Gaming Ergonomis'},
                      'price': {'type': 'number', 'example': 1250000},
                      'stock': {'type': 'integer', 'example': 10}
                  }}}}}}},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Role tidak diizinkan'},
        404: {'description': 'Produk tidak ditemukan'}
    }
})
def get_product_by_id(product_id):
    item = db.session.get(Product, product_id)

    if item is None:
        return jsonify({"status": "fail", "message": "Produk tidak ditemukan"}), 404

    return jsonify({"status": "success", "data": item.to_dict()}), 200


# 3. CREATE: Tambah Produk
@product_db_bp.route("", methods=["POST"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MySQL Products'],
    'summary': 'Menambahkan produk baru (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'requestBody': {
        'required': True,
        'content': {'application/json': {'schema': {
            'type': 'object',
            'required': ['name', 'price'],
            'properties': {
                'name': {'type': 'string', 'example': 'SSD NVMe 1TB'},
                'price': {'type': 'number', 'example': 1350000},
                'stock': {'type': 'integer', 'default': 0, 'example': 25}
            }
        }}}
    },
    'responses': {
        201: {'description': 'Produk berhasil disimpan ke database'},
        400: {'description': 'Payload tidak valid (nama/harga/stok)'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'}
    }
})
def create_product():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return (
            jsonify(
                {"status": "fail", "message": "Request harus berisi JSON yang valid"}
            ),
            400,
        )

    name = data.get("name")
    price = data.get("price")
    stock = data.get("stock", 0)

    if not isinstance(name, str) or not name.strip():
        return jsonify({"status": "fail", "message": "Nama produk wajib diisi"}), 400

    if price is None or isinstance(price, bool):
        return jsonify({"status": "fail", "message": "Harga wajib diisi"}), 400

    try:
        price = float(price)
        stock = int(stock)

        if price <= 0 or stock < 0:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        return (
            jsonify(
                {
                    "status": "fail",
                    "message": "Harga harus lebih dari 0 dan stok tidak boleh negatif",
                }
            ),
            400,
        )

    new_item = Product(name=name.strip(), price=price, stock=stock)

    db.session.add(new_item)
    db.session.commit()

    return (
        jsonify(
            {
                "status": "success",
                "message": "Produk berhasil disimpan ke database",
                "data": new_item.to_dict(),
            }
        ),
        201,
    )


# 4. UPDATE: Perbarui Produk
@product_db_bp.route("/<int:product_id>", methods=["PUT"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MySQL Products'],
    'summary': 'Memperbarui produk berdasarkan ID (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'product_id', 'in': 'path', 'required': True,
        'schema': {'type': 'integer'}, 'description': 'ID produk'
    }],
    'requestBody': {
        'required': True,
        'content': {'application/json': {'schema': {
            'type': 'object',
            'properties': {
                'name': {'type': 'string', 'example': 'Kursi Gaming Pro'},
                'price': {'type': 'number', 'example': 1450000},
                'stock': {'type': 'integer', 'example': 8}
            }
        }}}
    },
    'responses': {
        200: {'description': 'Produk berhasil diperbarui'},
        400: {'description': 'Payload tidak valid'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'},
        404: {'description': 'Produk tidak ditemukan'}
    }
})
def update_product(product_id):
    item = db.session.get(Product, product_id)

    if item is None:
        return jsonify({"status": "fail", "message": "Produk tidak ditemukan"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return (
            jsonify(
                {"status": "fail", "message": "Request harus berisi JSON yang valid"}
            ),
            400,
        )

    if "name" in data:
        if not isinstance(data["name"], str) or not data["name"].strip():
            return (
                jsonify(
                    {"status": "fail", "message": "Nama produk tidak boleh kosong"}
                ),
                400,
            )

        item.name = data["name"].strip()

    if "price" in data:
        try:
            if isinstance(data["price"], bool):
                raise ValueError

            price = float(data["price"])

            if price <= 0:
                raise ValueError

            item.price = price
        except (ValueError, TypeError, OverflowError):
            return (
                jsonify(
                    {
                        "status": "fail",
                        "message": "Harga harus berupa angka lebih dari 0",
                    }
                ),
                400,
            )

    if "stock" in data:
        try:
            if isinstance(data["stock"], bool):
                raise ValueError

            stock = int(data["stock"])

            if stock < 0 or float(data["stock"]) != stock:
                raise ValueError

            item.stock = stock
        except (ValueError, TypeError, OverflowError):
            return (
                jsonify(
                    {
                        "status": "fail",
                        "message": "Stok harus berupa bilangan bulat nonnegatif",
                    }
                ),
                400,
            )

    db.session.commit()

    return (
        jsonify(
            {
                "status": "success",
                "message": "Produk berhasil diperbarui",
                "data": item.to_dict(),
            }
        ),
        200,
    )


# 5. DELETE: Hapus Produk
@product_db_bp.route("/<int:product_id>", methods=["DELETE"])
@jwt_required()
@role_required("admin")
@swag_from({
    'tags': ['MySQL Products'],
    'summary': 'Menghapus produk berdasarkan ID (Khusus Admin)',
    'security': [{'BearerAuth': []}],
    'parameters': [{
        'name': 'product_id', 'in': 'path', 'required': True,
        'schema': {'type': 'integer'}, 'description': 'ID produk'
    }],
    'responses': {
        200: {'description': 'Produk berhasil dihapus'},
        401: {'description': 'Token JWT diperlukan'},
        403: {'description': 'Akses ditolak: bukan role admin'},
        404: {'description': 'Produk tidak ditemukan'}
    }
})
def delete_product(product_id):
    item = db.session.get(Product, product_id)

    if item is None:
        return jsonify({"status": "fail", "message": "Produk tidak ditemukan"}), 404

    db.session.delete(item)
    db.session.commit()

    return (
        jsonify(
            {"status": "success", "message": "Produk berhasil dihapus dari database"}
        ),
        200,
    )
