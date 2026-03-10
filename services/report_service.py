from models import db
from models.sale import Sale
from models.sale_item import SaleItem
from models.product import Product
from sqlalchemy import func
from datetime import datetime, timezone, timedelta

PKT = timezone(timedelta(hours=5))

class ReportService:
    """Dashboard statistics and sales reports using Pakistan timezone."""

    @staticmethod
    def get_dashboard_stats():
        today = datetime.now(PKT).date()

        today_sales = db.session.query(
            func.count(Sale.id),
            func.sum(Sale.total_amount)
        ).filter(func.date(Sale.date_time) == today).first()

        today_profit = db.session.query(
            func.sum((SaleItem.price - SaleItem.buy_price) * SaleItem.quantity)
        ).join(Sale).filter(func.date(Sale.date_time) == today).scalar() or 0

        total_profit = db.session.query(
            func.sum((SaleItem.price - SaleItem.buy_price) * SaleItem.quantity)
        ).scalar() or 0

        low_stock_count = Product.query.filter(
            Product.quantity <= Product.low_stock_threshold, Product.quantity > 0
        ).count()
        out_of_stock_count = Product.query.filter(Product.quantity == 0).count()
        total_products = Product.query.count()

        top_products = db.session.query(
            Product.name,
            func.sum(SaleItem.quantity).label('total_sold')
        ).join(SaleItem).join(Sale).filter(func.date(Sale.date_time) == today)\
        .group_by(Product.id).order_by(func.sum(SaleItem.quantity).desc()).limit(5).all()

        return {
            "today_revenue": float(today_sales[1] or 0),
            "today_transactions": today_sales[0] or 0,
            "today_profit": float(today_profit),
            "total_profit": float(total_profit),
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "total_products": total_products,
            "top_products_today": [{"name": p[0], "sold": p[1]} for p in top_products]
        }

    @staticmethod
    def get_sales_history(filters=None):
        query = Sale.query
        if filters:
            if filters.get('start_date'):
                query = query.filter(Sale.date_time >= filters['start_date'])
            if filters.get('end_date'):
                query = query.filter(Sale.date_time <= filters['end_date'])
        return query.order_by(Sale.date_time.desc()).all()
