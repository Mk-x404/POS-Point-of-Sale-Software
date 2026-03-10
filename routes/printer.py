from flask import Blueprint, send_file, abort
from sqlalchemy.orm import joinedload
from models import db
from models.sale import Sale
from models.sale_item import SaleItem
from services.printer_service import PrinterService
from services.pdf_service import PdfService
from routes.utils import api_success, api_error

printer_bp = Blueprint('printer', __name__)

@printer_bp.route('/api/print-receipt/<int:sale_id>', methods=['POST'])
def print_receipt(sale_id):
    """Print a thermal receipt for a given sale."""
    sale = db.get_or_404(Sale, sale_id)
    result = PrinterService.print_receipt(sale)
    if result['success']:
        return api_success(message=result['message'])
    else:
        return api_error(result['message'], status=500)

@printer_bp.route('/api/view-pdf-receipt/<int:sale_id>')
def view_pdf_receipt(sale_id):
    """Generate and return a modern PDF receipt."""
    # Eager load items and products to ensure everything is ready for PDF generation
    from sqlalchemy.orm import joinedload
    from models.sale_item import SaleItem
    
    sale = db.session.query(Sale).options(
        joinedload(Sale.items).joinedload(SaleItem.product)
    ).filter_by(id=sale_id).first()
    
    if not sale:
        return api_error("Sale not found", status=404)
        
    try:
        from flask_login import current_user
        cashier_name = current_user.username if current_user.is_authenticated else "Admin"
        pdf_buffer = PdfService.generate_receipt_pdf(sale, cashier_name=cashier_name)
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=False,
            download_name=f'receipt_{sale.id}.pdf'
        )
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return api_error(str(e), status=500)
