from flask import Blueprint
from services.report_service import ReportService
from routes.utils import api_success, api_error

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/api/dashboard/stats', methods=['GET'])
def get_stats():
    try:
        stats = ReportService.get_dashboard_stats()
        return api_success(data=stats)
    except Exception as e:
        return api_error("Failed to fetch dashboard stats", details=str(e), status=500)

@dashboard_bp.route('/api/dashboard/reset', methods=['POST'])
def reset_stats():
    """Return zeroed stats for frontend-only reset (no DB changes)."""
    return api_success(data={
        "today_revenue": 0,
        "today_transactions": 0,
        "today_profit": 0,
        "total_profit": 0,
        "low_stock_count": 0,
        "out_of_stock_count": 0,
        "total_products": 0,
        "top_products_today": []
    }, message="Dashboard metrics reset")
