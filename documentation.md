# LitePOS - Offline POS Documentation

## Keyboard Shortcuts
- **F1**: Switch to Billing View and Focus Search.
- **F2**: Immediate Checkout (from Billing View).
- **F3**: Print Last Receipt (Planned).

## Database Schema
The system uses SQLite (`pos.db`) with the following tables:
- `products`: Product details, barcodes, and stock.
- `categories`: Product categorization.
- `sales`: Transaction headers.
- `sale_items`: Line items for each sale.

## Running the Application
1. Install dependencies: `pip install flask reportlab openpyxl`
2. Run the server: `python app.py`
3. Open browser: `http://localhost:8000`

## Troubleshooting
- **Database Error**: Ensure `pos.db` is not open in another tool. Reset by deleting `pos.db` and running `python database.py`.
- **Receipts Not Opening**: Check if popups are blocked in your browser.
- **Offline Use**: The system does not require internet; all files are local.
