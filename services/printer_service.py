"""
Thermal Printer Service — Connected to the New Polished PDF System
Sends the final graphical PDF receipt directly to the default Windows printer.
"""
import os
import logging
from flask_login import current_user

logger = logging.getLogger(__name__)

class PrinterService:
    """Handles sending the polished PDF receipt to the physical printer."""

    @staticmethod
    def print_receipt(sale):
        """
        Send the modern PDF receipt to the default Windows printer.
        Args: sale — Sale model instance
        Returns: dict with success status and message
        """
        try:
            import win32api
            import win32print
            
            # 1. Locate or generate the PDF
            pdf_path = sale.invoice_path
            
            # If for some reason the invoice wasn't saved to disk during checkout, generate it now
            if not pdf_path or not os.path.exists(pdf_path):
                from services.pdf_service import PdfService
                import tempfile
                try:
                    cashier_name = current_user.username if current_user.is_authenticated else "Admin"
                except Exception:
                    cashier_name = "Admin"
                    
                pdf_buffer = PdfService.generate_receipt_pdf(sale, cashier_name=cashier_name)
                
                # Save temporary PDF for printing
                pdf_path = os.path.join(tempfile.gettempdir(), f"print_temp_{sale.id}.pdf")
                with open(pdf_path, 'wb') as f:
                    f.write(pdf_buffer.read())

            # 2. Identify the default Windows printer
            printer_name = win32print.GetDefaultPrinter()
            if not printer_name:
                raise RuntimeError("No default printer configured in Windows.")

            logger.info(f"Sending polished PDF receipt ({pdf_path}) to printer: {printer_name}")

            # 3. Print the PDF document using the Windows Shell print verb
            # This relies on the default OS PDF handler to spool the document
            win32api.ShellExecute(0, "print", pdf_path, None, ".", 0)
            
            return {"success": True, "message": f"Polished PDF sent to {printer_name}"}

        except ImportError:
            logger.warning("win32print or win32api not available")
            return {"success": False, "message": "Printer libraries not installed on host."}
        except Exception as e:
            logger.error(f"Printer PDF failed: {e}")
            return {"success": False, "message": f"Print failed: {str(e)}"}
