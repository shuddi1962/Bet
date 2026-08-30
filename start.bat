@echo off
cd /d "%~dp0"
cd apps\web
echo Starting Frontend on port 3000...
start "Frontend" cmd /c "npm run dev"
cd ..\..
cd apps\api
echo Starting API on port 8000...
start "API" cmd /c "python start_api.py"
echo.
echo Servers starting...
echo Frontend: http://localhost:3000
echo API: http://localhost:8000
echo.
pause
