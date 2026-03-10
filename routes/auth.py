from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models.user import User
from models import db
from routes.utils import api_success, api_error
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return api_error("Username and password are required")
        
    user = User.query.filter_by(username=username).first()
    if user and user.check_password(password):
        login_user(user, remember=True)
        user.last_login = datetime.utcnow()
        db.session.commit()
        return api_success(data=user.to_dict(), message="Login successful")
    
    return api_error("Invalid username or password", status=401)

@auth_bp.route('/api/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return api_success(message="Logged out successfully")

@auth_bp.route('/api/me', methods=['GET'])
def get_current_user():
    if current_user.is_authenticated:
        return api_success(data=current_user.to_dict())
    return api_error("Not authenticated", status=401)
