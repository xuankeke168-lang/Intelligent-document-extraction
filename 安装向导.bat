@echo off
chcp 65001 > nul
title Document Extractor

echo.
echo =============================================
echo    Document Extractor Installer
echo =============================================
echo.

set SCRIPT_DIR=%~dp0
set PYTHON=

if exist "%SCRIPT_DIR%runtime\python.exe" goto :found_python
if exist "C:\Python313\python.exe" goto :found_cpython
if exist "C:\Users\Administrator\AppData\Local\Programs\Python\Python313\python.exe" goto :found_cpython

echo Downloading Python...
powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip' -OutFile '%SCRIPT_DIR%runtime.zip' -UseBasicParsing"

if not exist "%SCRIPT_DIR%runtime.zip" goto :error_download

powershell -Command "Expand-Archive -Path '%SCRIPT_DIR%runtime.zip' -DestinationPath '%SCRIPT_DIR%runtime' -Force"
del "%SCRIPT_DIR%runtime.zip"

if not exist "%SCRIPT_DIR%runtime\python.exe" goto :error_python

if exist "%SCRIPT_DIR%runtime\python311._pth" echo import site>> "%SCRIPT_DIR%runtime\python311._pth"

powershell -Command "Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%SCRIPT_DIR%get-pip.py' -UseBasicParsing"
if exist "%SCRIPT_DIR%get-pip.py" (
    "%SCRIPT_DIR%runtime\python.exe" "%SCRIPT_DIR%get-pip.py"
    del "%SCRIPT_DIR%get-pip.py"
)

:found_python
set PYTHON=%SCRIPT_DIR%runtime\python.exe
goto :check_pip

:found_cpython
set PYTHON=C:\Users\Administrator\AppData\Local\Programs\Python\Python313\python.exe

:check_pip
echo.
echo [2/4] Checking pip...
%PYTHON% -m pip --version
if errorlevel 1 goto :error_pip
echo.

:check_deps
echo [3/4] Checking dependencies...
%PYTHON% -m pip show fastapi > nul 2>&1
if errorlevel 1 goto :install_deps
goto :start

:install_deps
echo Installing dependencies...
cd /d "%SCRIPT_DIR%backend"
"%PYTHON%" -m pip install -r requirements.txt --trusted-host mirrors.aliyun.com -i https://mirrors.aliyun.com/pypi/simple/
cd /d "%SCRIPT_DIR%"
if errorlevel 1 goto :error_deps
echo.

:start
echo [4/4] Starting service...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :3000 ^| findstr LISTENING') do taskkill /F /PID %%a
timeout /t 1 > nul

cd /d "%SCRIPT_DIR%backend"
start "" "%PYTHON%" main.py

echo.
echo =============================================
echo    Service starting...
echo =============================================
echo.
echo Open: http://localhost:3000
echo.
start "" "http://localhost:3000"
goto :end

:error_download
echo.
echo [ERROR] Download failed!
echo Check internet connection.
goto :end

:error_python
echo.
echo [ERROR] Python install failed!
goto :end

:error_pip
echo.
echo [ERROR] pip not available!
goto :end

:error_deps
echo.
echo [ERROR] Dependencies install failed!
goto :end

:end
pause
