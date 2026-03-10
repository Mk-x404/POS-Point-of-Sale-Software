from flask import Blueprint, request, send_file
from models import db
from models.sale import Sale
from services.report_service import ReportService
from routes.utils import api_success, api_error
import os

sales_bp = Blueprint('sales', __name__)

@sales_bp.route('/api/sales', methods=['GET'])
def get_sales():
    try:
        filters = {
            'start_date': request.args.get('start_date'),
            'end_date': request.args.get('end_date')
        }
        sales = ReportService.get_sales_history(filters)
        return api_success(data=[s.to_dict() for s in sales])
    except Exception as e:
        return api_error("Failed to fetch sales history", details=str(e), status=500)

@sales_bp.route('/api/sales/<int:id>', methods=['GET'])
def get_sale_detail(id):
    sale = db.get_or_404(Sale, id)
    return api_success(data=sale.to_dict())

@sales_bp.route('/api/sales/<int:id>/invoice', methods=['GET'])
def download_invoice(id):
    sale = db.get_or_404(Sale, id)
    if sale.invoice_path and os.path.exists(sale.invoice_path):
        return send_file(sale.invoice_path, as_attachment=True)
    return api_error("Invoice file not found", status=404)
