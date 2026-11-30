@echo off
title My Brain
cd /d "%~dp0"

where uv >nul 2>nul
if not errorlevel 1 goto run

echo.
echo First start: installing the helper tool "uv" - one time only, please wait...
powershell -ExecutionPolicy ByPass -NoProfile -Command "irm https://astral.sh/uv/install.ps1 | iex"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>nul
if errorlevel 1 goto nouv

:run
echo.
echo Starting My Brain. The first start downloads Python and takes 1-3 minutes...
uv run --no-project --python 3.12 --with-requirements backend\requirements.txt python scripts\run_local.py
echo.
echo My Brain stopped.
pause
exit /b

:nouv
echo.
echo Could not install uv automatically. Check your internet connection and try again.
pause
exit /b 1
