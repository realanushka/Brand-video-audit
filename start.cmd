@echo off
rem Starts the engine and the website, then opens the browser. Close the two new windows to stop.
cd /d "%~dp0"
if not exist web\node_modules (echo The web packages are missing. Run: cd web ^& npm ci & pause & exit /b 1)
if not exist web\.next\BUILD_ID (echo Preparing the website. This is needed once. & pushd web & call npm run build & popd)
if not exist web\.next\BUILD_ID (echo The website could not be prepared. Read the message above. & pause & exit /b 1)
start "ENGINE - keep this window open" cmd /k ".venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000"
start "WEBSITE - keep this window open" /d web cmd /k "npm run start"
echo Starting. The browser opens in about 15 seconds.
ping -n 16 127.0.0.1 >nul
start "" http://127.0.0.1:3000
