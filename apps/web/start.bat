@echo off
REM Football Intelligence - Start Both Servers

echo ========================================
echo  Football Intelligence Platform
echo  Starting servers...
echo ========================================

REM Start API server (port 3002)
echo Starting API server on port 3002...
start /B "" node server.cjs

REM Wait for API to be ready
timeout /t 2 /nobreak >nul

REM Start frontend server (port 3000)
echo Starting frontend on port 3000...
start /B "" node serve.cjs

timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo  Football Intelligence is READY!
echo ========================================
echo.
echo  Open your browser to:
echo.
echo     http://localhost:3000
echo.
echo  API server: http://localhost:3002
echo  AI status:  http://localhost:3002/api/ai/health
echo.
echo  Press Ctrl+C in this window to stop.
echo ========================================
echo.

REM Keep window open
pause
