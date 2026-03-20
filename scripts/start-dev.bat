@echo off
setlocal

set "ROOT_DIR=%~dp0.."
pushd "%ROOT_DIR%"

if not exist ".venv\Scripts\python.exe" (
    echo [SpecPilot] Python environment not found. Run scripts\install-deps.bat first.
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [SpecPilot] Frontend dependencies not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Opening backend and frontend in separate windows...
start "SpecPilot Backend" cmd /k "cd /d "%ROOT_DIR%" && .venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000"
start "SpecPilot Frontend" cmd /k "cd /d "%ROOT_DIR%\frontend" && npm run dev"

echo [SpecPilot] Backend: http://127.0.0.1:8000
echo [SpecPilot] Frontend: http://127.0.0.1:5173

popd
endlocal
