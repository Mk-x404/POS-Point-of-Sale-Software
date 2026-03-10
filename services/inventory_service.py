from models import db
from models.product import Product

class InventoryService:
    """
    Service layer for managing product inventory and stock levels.
    """
    @staticmethod
    def get_all_products():
        return Product.query.order_by(Product.name).all()

    @staticmethod
    def get_product_by_id(product_id):
        return db.session.get(Product, product_id)

    @staticmethod
    def get_product_by_barcode(barcode):
        return Product.query.filter_by(barcode=barcode).first()

    @staticmethod
    def update_stock(product_id, quantity_change):
        """
        Updates the stock quantity of a product.
        :param product_id: ID of the product
        :param quantity_change: Positive for stock-in, negative for stock-out
        :return: Updated Product object
        """
        product = db.session.get(Product, product_id)
        if not product:
            raise ValueError(f"Product with ID {product_id} not found")
        
        if product.quantity + quantity_change < 0:
            raise ValueError(f"Insufficient stock for {product.name}")
            
        product.quantity += quantity_change
        return product

    @staticmethod
    def get_low_stock_products():
        return Product.query.filter(Product.quantity <= Product.low_stock_threshold).all()
