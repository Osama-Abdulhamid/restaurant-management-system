@echo off
REM ===== Restaurant Management System launcher (Windows) =====
echo Starting Restaurant Management System...
python main.py
if %errorlevel% neq 0 (
    echo.
    echo Could not start with 'python'. Trying 'py'...
    py main.py
)
echo.
pause
