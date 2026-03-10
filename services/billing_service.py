from models import db
from models.sale import Sale
from models.sale_item import SaleItem
from models.product import Product
from datetime import datetime, timezone, timedelta
import os

PKT = timezone(timedelta(hours=5))

class BillingService:
    """Processes sales atomically with buy_price snapshot and PDF invoice."""

    @staticmethod
    def process_checkout(sale_data):
        try:
            items_to_process = []
            for item in sale_data.get('items', []):
                product = db.session.query(Product).with_for_update().filter_by(id=item['product_id']).first()
                if not product:
                    raise ValueError(f"Product ID {item['product_id']} not found")
                if product.quantity < item['quantity']:
                    raise ValueError(f"Insufficient stock for {product.name} (Available: {product.quantity}, Requested: {item['quantity']})")
                items_to_process.append((product, item))

            now = datetime.now(PKT)
            sale = Sale(
                date_time=now,
                subtotal=sale_data['subtotal'],
                discount_percent=sale_data.get('discount_percent', 0),
                discount_amount=sale_data.get('discount_amount', 0),
                tax_rate=sale_data.get('tax_rate', 0),
                tax_amount=sale_data.get('tax_amount', 0),
                total_amount=sale_data['total_amount'],
                payment_method=sale_data.get('payment_method', 'cash'),
                customer_name=sale_data.get('customer_name', ''),
                cash_received=sale_data.get('cash_received', 0),
                change_amount=sale_data.get('change_amount', 0)
            )
            db.session.add(sale)
            db.session.flush()

            for product, item_data in items_to_process:
                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=product.id,
                    quantity=item_data['quantity'],
                    price=item_data['price'],
                    buy_price=product.buy_price
                )
                db.session.add(sale_item)
                product.quantity -= item_data['quantity']

            # Flush to ensure sale.items is populated for the PdfService
            db.session.flush()

            # Generate PDF Invoice and save to disk
            try:
                invoice_path = BillingService._generate_invoice(sale, items_to_process, now)
                sale.invoice_path = invoice_path
            except Exception:
                pass  # Don't block sale on invoice failure

            db.session.commit()
            return sale
        except Exception as e:
            db.session.rollback()
            raise e

    @staticmethod
    def _generate_invoice(sale, items, now):
        import os
        from flask_login import current_user
        from services.pdf_service import PdfService

        invoice_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'invoices')
        os.makedirs(invoice_dir, exist_ok=True)
        filename = f"INV-{sale.id}-{now.strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = os.path.join(invoice_dir, filename)

        try:
            cashier_name = current_user.username if current_user.is_authenticated else "Admin"
        except Exception:
            cashier_name = "Admin"

        # Generate the polished PDF
        pdf_buffer = PdfService.generate_receipt_pdf(sale, cashier_name=cashier_name)

        # Save it to disk for audit/history
        with open(filepath, 'wb') as f:
            f.write(pdf_buffer.read())

        return filepath
