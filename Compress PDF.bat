@echo off
cd /d "%~dp0"
title PDF Presentation Compressor

:: Check for official Python launcher 'py', then fallback to 'python'
where py >nul 2>&1
if %ERRORLEVEL% equ 0 (
    py -3 compress_pdf.py %*
    goto end
)

where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python compress_pdf.py %*
    goto end
)

echo.
echo =======================================================
echo Error: Python was not found on your system.
echo Please install Python 3 from:
echo   https://www.python.org/downloads/
echo.
echo Tip: During installation, check "Add python.exe to PATH"
echo =======================================================
echo.

:end
echo.
pause
