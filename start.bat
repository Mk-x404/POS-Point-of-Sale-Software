@echo off
TITLE Mechanical Parts POS
COLOR 0A
cd /d D:\POS
echo Starting POS server...
echo Open browser at: http://127.0.0.1:5000
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:5000
C:\Users\Admin\anaconda3\python.exe app.py
pause