@echo off
title Amel QC System Starter
echo ====================================================
echo Menjalankan Backend (FastAPI) dan Frontend (Next.js)
echo ====================================================

echo [1/2] Menjalankan Backend FastAPI di jendela baru...
start "Backend - FastAPI" cmd /k "cd /d "%~dp0amel-qc-system\backend" && .venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"

echo [2/2] Menjalankan Frontend Next.js di jendela baru...
start "Frontend - Next.js" cmd /k "cd /d "%~dp0amel-qc-system\frontend" && npm.cmd run dev"

echo.
echo ====================================================
echo Kedua server sedang berjalan!
echo Backend API : http://localhost:8000/docs
echo Website QC  : http://localhost:3000/login
echo ====================================================
echo Membuka browser ke http://localhost:3000/login...
timeout /t 3 /nobreak >nul
start http://localhost:3000/login
echo.
echo Jangan tutup jendela terminal Backend dan Frontend!
pause
