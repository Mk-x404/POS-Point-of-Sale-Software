from flask import Blueprint, request, send_file
from models import db
from models.product import Product
from models.category import Category
from routes.utils import api_success, api_error
from sqlalchemy.exc import IntegrityError
import bleach, csv, io, os, re
from datetime import datetime, timezone, timedelta

products_bp = Blueprint('products', __name__)

PKT = timezone(timedelta(hours=5))

def _normalize_header(h):
    """Normalize CSV header: lowercase, strip, spaces/hyphens → underscores."""
    return re.sub(r'[\s\-]+', '_', h.strip().lower())

@products_bp.route('/api/products', methods=['GET'])
def get_products():
    try:
        products = Product.query.order_by(Product.name).all()
        return api_success(data=[p.to_dict() for p in products])
    except Exception as e:
        return api_error(error="Failed to fetch products", details=str(e), status=500)

@products_bp.route('/api/products', methods=['POST'])
def add_product():
    data = request.json
    if not data or not data.get('name'):
        return api_error("Product name is required")
    name = bleach.clean(data['name'])
    try:
        product = Product(
            name=name,
            brand=bleach.clean(data.get('brand', '')),
            model_number=bleach.clean(data.get('model_number', '')),
            category_id=data['category_id'],
            barcode=data['barcode'],
            buy_price=data.get('buy_price', 0),
            sell_price=data.get('sell_price', 0),
            quantity=data.get('quantity', 0),
            low_stock_threshold=data.get('low_stock_threshold', 10)
        )
        db.session.add(product)
        db.session.commit()
        return api_success(data=product.to_dict(), message="Product added successfully", status=201)
    except IntegrityError:
        db.session.rollback()
        return api_error("Barcode already exists", status=409)
    except Exception as e:
        db.session.rollback()
        return api_error("Failed to add product", details=str(e), status=500)

@products_bp.route('/api/products/<int:id>', methods=['PUT'])
def update_product(id):
    product = db.get_or_404(Product, id)
    data = request.json
    try:
        # Robust duplicate check (excluding self)
        name = bleach.clean(data.get('name', product.name))
        barcode = bleach.clean(data.get('barcode', product.barcode))
        
        existing = Product.query.filter(
            (Product.name == name) | (Product.barcode == barcode),
            Product.id != id
        ).first()
        
        if existing:
            return api_error("A product with this name or barcode already exists.", status=409)

        product.name = name
        product.brand = bleach.clean(data.get('brand', product.brand))
        product.model_number = bleach.clean(data.get('model_number', product.model_number))
        product.category_id = data.get('category_id', product.category_id)
        product.barcode = data.get('barcode', product.barcode)
        product.buy_price = data.get('buy_price', product.buy_price)
        product.sell_price = data.get('sell_price', product.sell_price)
        product.quantity = data.get('quantity', product.quantity)
        product.low_stock_threshold = data.get('low_stock_threshold', product.low_stock_threshold)
        db.session.commit()
        return api_success(data=product.to_dict(), message="Product updated successfully")
    except IntegrityError:
        db.session.rollback()
        return api_error("Barcode already exists", status=409)
    except Exception as e:
        db.session.rollback()
        return api_error("Failed to update product", details=str(e), status=500)

@products_bp.route('/api/products/<int:id>', methods=['DELETE'])
def delete_product(id):
    product = db.get_or_404(Product, id)
    try:
        db.session.delete(product)
        db.session.commit()
        return api_success(message="Product deleted successfully")
    except Exception as e:
        db.session.rollback()
        return api_error("Failed to delete product", details=str(e), status=500)

# ---- CSV IMPORT (robust header mapping) ----
@products_bp.route('/api/products/import-csv', methods=['POST'])
def import_csv():
    if 'file' not in request.files:
        return api_error("No file uploaded")
    file = request.files['file']
    if not file.filename.endswith('.csv'):
        return api_error("Only CSV files are allowed")

    try:
        raw = file.stream.read()
        # Try utf-8-sig first (handles BOM), fallback to latin-1
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('latin-1')

        stream = io.StringIO(text)
        reader = csv.DictReader(stream)

        if not reader.fieldnames:
            return api_error("CSV file is empty or has no headers")

        # Normalize all headers: "Buy Price" → "buy_price", "Model Number" → "model_number"
        norm_map = {}
        for f in reader.fieldnames:
            norm_map[f] = _normalize_header(f)

        # Verify required columns exist
        norm_values = set(norm_map.values())
        required = {'name', 'category', 'buy_price', 'sell_price', 'quantity'}
        # Also accept 'buying_price'/'selling_price' as aliases
        alias_map = {'buying_price': 'buy_price', 'selling_price': 'sell_price'}

        actual_required = set()
        for r in required:
            if r in norm_values:
                actual_required.add(r)
            elif r in alias_map.values():
                # Check if alias is present
                alias_key = [k for k, v in alias_map.items() if v == r]
                if any(a in norm_values for a in alias_key):
                    actual_required.add(r)

        missing = required - actual_required
        if missing:
            return api_error(f"CSV missing required columns: {', '.join(missing)}. Found: {', '.join(norm_values)}")

        imported = 0
        skipped = []

        for idx, raw_row in enumerate(reader, start=2):
            # Normalize row keys
            row = {}
            for orig_key, value in raw_row.items():
                norm_key = norm_map.get(orig_key, _normalize_header(orig_key))
                # Handle aliases
                norm_key = alias_map.get(norm_key, norm_key)
                row[norm_key] = (value or '').strip()

            name = bleach.clean(row.get('name', ''))
            if not name:
                skipped.append(f"Row {idx}: Missing name")
                continue

            try:
                buy_p = float(row.get('buy_price', 0))
                sell_p = float(row.get('sell_price', 0))
                qty = int(float(row.get('quantity', 0)))
            except (ValueError, TypeError):
                skipped.append(f"Row {idx}: Invalid numeric values")
                continue

            # Category: get or create
            cat_name = bleach.clean(row.get('category', 'General'))
            cat = Category.query.filter_by(name=cat_name).first()
            if not cat:
                cat = Category(name=cat_name)
                db.session.add(cat)
                db.session.flush()

            # Barcode: use provided or auto-generate
            barcode = row.get('barcode', '').strip()
            if not barcode:
                barcode = f"IMP-{datetime.now(PKT).strftime('%H%M%S')}-{idx}"

            # Duplicate check by barcode
            if Product.query.filter_by(barcode=barcode).first():
                skipped.append(f"Row {idx}: Duplicate barcode '{barcode}'")
                continue

            product = Product(
                name=name,
                brand=bleach.clean(row.get('brand', '')),
                model_number=bleach.clean(row.get('model_number', '')),
                category_id=cat.id,
                barcode=barcode,
                buy_price=buy_p,
                sell_price=sell_p,
                quantity=qty
            )
            db.session.add(product)
            imported += 1

        db.session.commit()
        msg = f"Successfully imported {imported} products."
        if skipped:
            msg += f" Skipped {len(skipped)} rows."
        return api_success(
            data={"imported": imported, "skipped": skipped},
            message=msg,
            status=201
        )
    except Exception as e:
        db.session.rollback()
        return api_error("CSV import failed", details=str(e), status=500)

# ---- CSV EXPORT ----
@products_bp.route('/api/products/export-csv', methods=['GET'])
def export_csv():
    try:
        products = Product.query.order_by(Product.name).all()
        si = io.StringIO()
        writer = csv.writer(si)
        writer.writerow(['Name', 'Brand', 'Model Number', 'Category', 'Barcode', 'Buy Price', 'Sell Price', 'Quantity'])
        for p in products:
            writer.writerow([p.name, p.brand, p.model_number, p.category.name if p.category else '', p.barcode, p.buy_price, p.sell_price, p.quantity])
        output = io.BytesIO(si.getvalue().encode('utf-8-sig'))
        output.seek(0)
        now = datetime.now(PKT)
        return send_file(output, mimetype='text/csv', as_attachment=True, download_name=f"products_{now.strftime('%Y%m%d_%H%M%S')}.csv")
    except Exception as e:
        return api_error("Export failed", details=str(e), status=500)

