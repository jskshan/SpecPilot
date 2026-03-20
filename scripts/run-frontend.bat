@echo off
setlocal

set "ROOT_DIR=%~dp0.."
pushd "%ROOT_DIR%\frontend"

if not exist "node_modules" (
    echo [SpecPilot] Frontend dependencies not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Starting frontend at http://127.0.0.1:5173 ...
call npm run dev

popd
endlocal
