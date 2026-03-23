@echo off
setlocal

set "ROOT_DIR=%~dp0.."
if "%SPEC_PILOT_API_BASE_URL%"=="" set "SPEC_PILOT_API_BASE_URL=http://127.0.0.1:8000"
if "%SPEC_PILOT_MACHINE_NAME%"=="" set "SPEC_PILOT_MACHINE_NAME=local-dev-machine"
if "%SPEC_PILOT_REPO_PATH%"=="" set "SPEC_PILOT_REPO_PATH=D:\repos\sample-csharp-service"
if "%SPEC_PILOT_CODE_COMMAND%"=="" set "SPEC_PILOT_CODE_COMMAND=code"
if "%SPEC_PILOT_EXTENSION_DEV_PATH%"=="" set "SPEC_PILOT_EXTENSION_DEV_PATH=%ROOT_DIR%\vscode-extension"
if "%SPEC_PILOT_BRIDGE_NAMESPACE%"=="" set "SPEC_PILOT_BRIDGE_NAMESPACE=desktop-agent"

pushd "%ROOT_DIR%"

if not exist ".venv\Scripts\python.exe" (
    echo [SpecPilot] Python environment not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Running desktop agent once...
echo [SpecPilot] API base URL: %SPEC_PILOT_API_BASE_URL%
echo [SpecPilot] Machine name: %SPEC_PILOT_MACHINE_NAME%
echo [SpecPilot] Repo path: %SPEC_PILOT_REPO_PATH%
echo [SpecPilot] Code command: %SPEC_PILOT_CODE_COMMAND%
echo [SpecPilot] Extension dev path: %SPEC_PILOT_EXTENSION_DEV_PATH%
echo [SpecPilot] Bridge namespace: %SPEC_PILOT_BRIDGE_NAMESPACE%
call ".venv\Scripts\python.exe" ".\desktop-agent\src\main.py"

popd
endlocal
