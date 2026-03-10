import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-12345')
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', f"sqlite:///{os.path.join(BASE_DIR, 'database', 'pos.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TEMPLATES_AUTO_RELOAD = True
    SEND_FILE_MAX_AGE_DEFAULT = 0
    
    # POS Specific Config
    LOW_STOCK_THRESHOLD = 10
    ITEMS_PER_PAGE = 20
    
    # Path configs
    INVOICE_DIR = os.path.join(BASE_DIR, "invoices")
    EXPORT_DIR = os.path.join(BASE_DIR, "exports")
    REPORT_DIR = os.path.join(BASE_DIR, "reports")
    BACKUP_DIR = os.path.join(BASE_DIR, "backups")

    @staticmethod
    def init_app(app):
        for path in [Config.INVOICE_DIR, Config.EXPORT_DIR, Config.REPORT_DIR, Config.BACKUP_DIR, os.path.join(Config.BASE_DIR, 'database')]:
            if not os.path.exists(path):
                os.makedirs(path)
