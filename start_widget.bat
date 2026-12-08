@echo off
cd /d "%~dp0"
rem 1) launchers from PATH
where pyw >NUL 2>NUL
if not errorlevel 1 ( start "" pyw crypto_widget.py & exit /b )
where pythonw >NUL 2>NUL
if not errorlevel 1 ( start "" pythonw crypto_widget.py & exit /b )
rem 2) usual install folders
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%ProgramFiles%\Python3*" "%ProgramFiles(x86)%\Python3*" "C:\Python3*" "D:\Python3*") do (
  if exist "%%~D\pythonw.exe" ( start "" "%%~D\pythonw.exe" crypto_widget.py & exit /b )
)
rem 3) python.exe in PATH (console stays minimized)
where python >NUL 2>NUL
if not errorlevel 1 ( start "" /min python crypto_widget.py & exit /b )
where py >NUL 2>NUL
if not errorlevel 1 ( start "" /min py crypto_widget.py & exit /b )
echo Python was not found on this computer.
echo Start the widget the same way you start PC Agent, or install Python from python.org
echo (tick "Add python.exe to PATH" in the installer).
pause
