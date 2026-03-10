from . import db
from datetime import datetime

class Sale(db.Model):
    """
    Represents a completed sales transaction.
    Contains totals, customer info, and timestamps.
    """
    __tablename__ = 'sales'
    id = db.Column(db.Integer, primary_key=True)
    date_time = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    subtotal = db.Column(db.Float, nullable=False)
    discount_percent = db.Column(db.Float, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='cash')
    customer_name = db.Column(db.String(200), default='')
    cash_received = db.Column(db.Float, default=0.0)
    change_amount = db.Column(db.Float, default=0.0)
    invoice_path = db.Column(db.String(500))

    items = db.relationship('SaleItem', backref='sale', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'date_time': self.date_time.isoformat() if self.date_time else None,
            'subtotal': self.subtotal,
            'discount_percent': self.discount_percent,
            'discount_amount': self.discount_amount,
            'tax_rate': self.tax_rate,
            'tax_amount': self.tax_amount,
            'total_amount': self.total_amount,
            'payment_method': self.payment_method,
            'customer_name': self.customer_name,
            'cash_received': self.cash_received,
            'change_amount': self.change_amount,
            'invoice_path': self.invoice_path,
            'items': [item.to_dict() for item in self.items]
        }
