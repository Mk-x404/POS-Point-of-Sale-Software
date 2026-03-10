from . import db
from datetime import datetime

class Product(db.Model):
    """
    Represents a product in the inventory.
    Tracks quantity, pricing, brand, model number, and stock thresholds.
    """
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    brand = db.Column(db.String(150), nullable=False, default='')
    model_number = db.Column(db.String(100), nullable=False, default='')
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    barcode = db.Column(db.String(50), unique=True, nullable=False, index=True)
    buy_price = db.Column(db.Float, nullable=False, default=0.0)
    sell_price = db.Column(db.Float, nullable=False, default=0.0)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=False, default=10)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'brand': self.brand,
            'model_number': self.model_number,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else 'Uncategorized',
            'barcode': self.barcode,
            'buy_price': self.buy_price,
            'sell_price': self.sell_price,
            'quantity': self.quantity,
            'low_stock_threshold': self.low_stock_threshold,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
