from flask import Blueprint, request
from services.billing_service import BillingService
from routes.utils import api_success, api_error
from models import db

billing_bp = Blueprint('billing', __name__)

@billing_bp.route('/api/checkout', methods=['POST'])
def checkout():
    data = request.json
    if not data or not data.get('items'):
        return api_error("Cart is empty or missing items")
        
    try:
        sale = BillingService.process_checkout(data)
        return api_success(
            data=sale.to_dict(),
            message="Sale completed successfully",
            status=201
        )
    except ValueError as e:
        return api_error(str(e), status=400)
    except Exception as e:
        return api_error("Checkout failed", details=str(e), status=500)
