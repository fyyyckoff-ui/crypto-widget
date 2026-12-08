@echo off
cd /d "%~dp0"
echo Starting widget...
py crypto_widget.py
echo.
echo Exit code: %errorlevel%
if exist "%USERPROFILE%\crypto_widget_error.log" (
  echo --- error log ---
  type "%USERPROFILE%\crypto_widget_error.log"
)
pause
