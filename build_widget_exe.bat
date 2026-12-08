@echo off
cd /d "%~dp0"
py -m pip install pyinstaller
py -m PyInstaller --onefile --noconsole --name CryptoWidget crypto_widget.py
echo.
echo Done: dist\CryptoWidget.exe
pause
