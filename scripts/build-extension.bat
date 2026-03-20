@echo off
setlocal

set "ROOT_DIR=%~dp0.."
pushd "%ROOT_DIR%\vscode-extension"

if not exist "node_modules" (
    echo [SpecPilot] VS Code extension dependencies not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Compiling VS Code extension...
call npm run compile

popd
endlocal
