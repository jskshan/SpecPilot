@echo off
setlocal

set "ROOT_DIR=%~dp0.."
if "%SPEC_PILOT_AGENT_PROFILE%"=="" set "SPEC_PILOT_AGENT_PROFILE=test-project-winforms"
set "START_WINDOW_MODE=%~1"
if "%START_WINDOW_MODE%"=="" set "START_WINDOW_MODE=%SPEC_PILOT_VSCODE_WINDOW_MODE%"
if "%START_WINDOW_MODE%"=="" set "START_WINDOW_MODE=hidden"

if /I not "%START_WINDOW_MODE%"=="normal" if /I not "%START_WINDOW_MODE%"=="minimized" if /I not "%START_WINDOW_MODE%"=="hidden" (
    echo [SpecPilot] Invalid VS Code window mode: %START_WINDOW_MODE%
    echo [SpecPilot] Use: scripts\start-dev.bat [normal^|minimized^|hidden]
    exit /b 1
)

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
start "SpecPilot Agent" cmd /k "cd /d "%ROOT_DIR%" && set SPEC_PILOT_AGENT_PROFILE=%SPEC_PILOT_AGENT_PROFILE% && set SPEC_PILOT_AGENT_MODE=watch && set SPEC_PILOT_VSCODE_WINDOW_MODE=%START_WINDOW_MODE% && call scripts\run-agent-profile.bat %SPEC_PILOT_AGENT_PROFILE%"

echo [SpecPilot] Backend: http://127.0.0.1:8000
echo [SpecPilot] Frontend: http://127.0.0.1:5173
echo [SpecPilot] Agent: auto-polling profile %SPEC_PILOT_AGENT_PROFILE%
echo [SpecPilot] VS Code window mode: %START_WINDOW_MODE%

popd
endlocal
