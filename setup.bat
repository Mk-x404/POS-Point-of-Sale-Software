@echo off
TITLE Mechanical Parts POS - Setup
COLOR 0A
echo ============================================
echo   Mechanical Parts POS - Environment Setup
echo ============================================
echo.

echo [1/3] Upgrading pip...
C:\Users\Admin\anaconda3\python.exe -m pip install --upgrade pip

echo.
echo [2/3] Installing all required packages...
C:\Users\Admin\anaconda3\python.exe -m pip install flask ^
                                                   flask-cors ^
                                                   flask-sqlalchemy ^
                                                   flask-migrate ^
                                                   flask-wtf ^
                                                   flask-compress ^
                                                   flask-caching ^
                                                   flask-limiter ^
                                                   pandas ^
                                                   reportlab ^
                                                   openpyxl ^
                                                   xlsxwriter ^
                                                   pillow ^
                                                   python-barcode ^
                                                   bleach ^
                                                   python-dotenv

echo.
echo [3/3] Verifying installation...
C:\Users\Admin\anaconda3\python.exe -c "import flask, flask_cors, flask_sqlalchemy, flask_migrate, pandas, reportlab, openpyxl, xlsxwriter, barcode; print('[OK] All packages verified successfully.')"

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] One or more packages failed. Check internet and retry.
    pause
    exit /b
)

:: Create required folders
mkdir D:\POS\invoices  2>nul
mkdir D:\POS\exports   2>nul
mkdir D:\POS\reports   2>nul
mkdir D:\POS\backups   2>nul
mkdir D:\POS\database  2>nul

echo.
echo ============================================
echo   Setup complete. Run start.bat to launch.
echo ============================================
pause