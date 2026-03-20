@echo off
setlocal

set "ROOT_DIR=%~dp0.."
pushd "%ROOT_DIR%"

if not exist ".venv\Scripts\python.exe" (
    echo [SpecPilot] Creating Python virtual environment...
    py -3.11 -m venv .venv
    if errorlevel 1 goto :error
)

echo [SpecPilot] Installing backend dependencies...
call ".venv\Scripts\python.exe" -m pip install -e ".\backend"
if errorlevel 1 goto :error

echo [SpecPilot] Installing desktop agent dependencies...
call ".venv\Scripts\python.exe" -m pip install -e ".\desktop-agent"
if errorlevel 1 goto :error

echo [SpecPilot] Installing frontend dependencies...
pushd "frontend"
call npm install
if errorlevel 1 goto :error
popd

echo [SpecPilot] Installing VS Code extension dependencies...
pushd "vscode-extension"
call npm install
if errorlevel 1 goto :error
popd

echo [SpecPilot] Dependency installation completed.
goto :done

:error
echo [SpecPilot] Dependency installation failed.
exit /b 1

:done
popd
endlocal
