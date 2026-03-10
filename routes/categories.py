from flask import Blueprint, request
from models import db
from models.category import Category
from routes.utils import api_success, api_error
from sqlalchemy.exc import IntegrityError

categories_bp = Blueprint('categories', __name__)

@categories_bp.route('/api/categories', methods=['GET'])
def get_categories():
    try:
        categories = Category.query.order_by(Category.name).all()
        return api_success(data=[c.to_dict() for c in categories])
    except Exception as e:
        return api_error("Failed to fetch categories", details=str(e), status=500)

@categories_bp.route('/api/categories', methods=['POST'])
def add_category():
    data = request.json
    if not data or not data.get('name'):
        return api_error("Category name is required")
        
    try:
        category = Category(name=data['name'])
        db.session.add(category)
        db.session.commit()
        return api_success(data=category.to_dict(), message="Category added successfully", status=201)
    except IntegrityError:
        db.session.rollback()
        return api_error("Category already exists", status=409)
    except Exception as e:
        db.session.rollback()
        return api_error("Failed to add category", details=str(e), status=500)

@categories_bp.route('/api/categories/<int:id>', methods=['DELETE'])
def delete_category(id):
    category = db.get_or_404(Category, id)
    if len(category.products) > 0:
        return api_error("Cannot delete category with associated products. Reassign products first.", status=409)
        
    try:
        db.session.delete(category)
        db.session.commit()
        return api_success(message="Category deleted successfully")
    except Exception as e:
        db.session.rollback()
        return api_error("Failed to delete category", details=str(e), status=500)
