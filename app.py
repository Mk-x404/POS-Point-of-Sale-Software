import os
import random
from flask import Flask, render_template, jsonify
from flask_cors import CORS
from flask_migrate import Migrate
from flask_compress import Compress
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import Config
from models import db
from routes.products import products_bp
from routes.categories import categories_bp
from routes.billing import billing_bp
from routes.sales import sales_bp
from routes.dashboard import dashboard_bp
from routes.printer import printer_bp
from routes.auth import auth_bp
from flask_wtf.csrf import CSRFProtect
from flask_login import LoginManager
from routes.utils import api_error

def create_app(config_class=Config):
    """Flask Application Factory."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

    CORS(app)
    db.init_app(app)
    Migrate(app, db)
    Compress(app)
    csrf = CSRFProtect(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    
    @login_manager.user_loader
    def load_user(user_id):
        from models.user import User
        return db.session.get(User, int(user_id))

    # Exempt file-upload endpoints from CSRF (they use multipart, not JSON)
    csrf.exempt(products_bp)
    csrf.exempt(printer_bp)

    Limiter(
        get_remote_address, app=app,
        default_limits=["500 per day", "100 per hour"],
        storage_uri="memory://",
    )

    config_class.init_app(app)

    app.register_blueprint(products_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(printer_bp)
    app.register_blueprint(auth_bp)

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.errorhandler(404)
    def not_found(e):
        return api_error("Resource not found", status=404)

    @app.errorhandler(500)
    def server_error(e):
        return api_error("Internal server error", status=500)

    @app.cli.command("init-db")
    def init_db():
        """Initialize database and seed sample data."""
        from models.product import Product
        from models.category import Category
        from models.user import User

        db.create_all()

        if User.query.filter_by(username='admin').count() == 0:
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            cashier = User(username='cashier', role='cashier')
            cashier.set_password('cashier123')
            db.session.add_all([admin, cashier])
            db.session.commit()
            print("Default users created: admin/admin123, cashier/cashier123")

        if Category.query.count() == 0:
            categories = ['Engine Parts', 'Brake System', 'Suspension', 'Electrical', 'Filters',
                          'Bearings', 'Hydraulics', 'Transmission']
            for name in categories:
                db.session.add(Category(name=name))
            db.session.commit()
            print("Categories seeded.")

        if Product.query.count() == 0:
            cats = Category.query.all()
            brands = ['Bosch', 'Denso', 'NGK', 'SKF', 'Gates', 'ACDelco', 'Timken', 'Monroe']
            for i in range(1, 101):
                cat = random.choice(cats)
                brand = random.choice(brands)
                buy = random.randint(100, 1000)
                p = Product(
                    name=f"{brand} {cat.name} {i:03d}",
                    brand=brand,
                    model_number=f"MDL-{brand[:2].upper()}{i:04d}",
                    category_id=cat.id,
                    barcode=f"SCAN-{i:04d}",
                    buy_price=buy,
                    sell_price=buy + random.randint(100, 500),
                    quantity=random.randint(0, 50)
                )
                db.session.add(p)
            db.session.commit()
            print("100 products seeded.")

        print("Database initialized.")

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=os.getenv('PORT', 5000))
