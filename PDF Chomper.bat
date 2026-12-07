@echo off
cd /d "%~dp0"
title PDF Chomper

:: Check for official Python launcher 'py', then fallback to 'python'
where py >nul 2>&1
if %ERRORLEVEL% equ 0 (
    py -3 pdf_chomper.py %*
    goto end
)

where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python pdf_chomper.py %*
    goto end
)

echo.
echo         .-----.
echo    __  /  o o  \    PDF Chomper needs Python 3 to run.
echo   (  \/   ___   )   Install it from https://www.python.org/downloads/
echo    '---\-------'
echo.
echo Tip: During installation, check "Add python.exe to PATH".
echo.

:end
echo.
pause
