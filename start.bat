@echo off
echo ===================================
echo   SuperBot - Starting Services
echo ===================================
echo.

REM Check if .env exists
if not exist .env (
    echo ERROR: .env file not found!
    echo Please copy .env.example to .env and configure your API keys.
    pause
    exit /b 1
)

echo [1/4] Starting PostgreSQL and Redis...
docker-compose up -d db redis
timeout /t 10

echo [2/4] Initializing database...
cd backend
python setup_db.py
cd ..

echo [3/4] Starting backend...
start cmd /k "cd backend && python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt && python -m uvicorn main:app --reload --port 8000"

echo [4/4] Starting frontend (if available)...
if exist frontend (
    timeout /t 5
    start cmd /k "cd frontend && npm install && npm run dev"
)

echo.
echo ===================================
echo   SuperBot Started Successfully!
echo ===================================
echo.
echo Backend API: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo Frontend: http://localhost:3000
echo.
echo Press any key to view logs...
pause
