@echo off
setlocal

set "ROOT_DIR=%~dp0.."
set "ARTIFACTS_DIR=%ROOT_DIR%\artifacts"
set "VSIX_PATH=%ARTIFACTS_DIR%\specpilot-vscode-extension.vsix"

pushd "%ROOT_DIR%\vscode-extension"

if not exist "node_modules" (
    echo [SpecPilot] VS Code extension dependencies not found. Run scripts\install-deps.bat first.
    exit /b 1
)

if not exist "%ARTIFACTS_DIR%" mkdir "%ARTIFACTS_DIR%"

echo [SpecPilot] Compiling VS Code extension...
call npm run compile
if errorlevel 1 goto :error

echo [SpecPilot] Packaging VSIX to %VSIX_PATH% ...
call npx --yes @vscode/vsce package --allow-missing-repository --out "%VSIX_PATH%"
if errorlevel 1 goto :error

echo [SpecPilot] VSIX created successfully.
echo [SpecPilot] Output: %VSIX_PATH%
goto :done

:error
echo [SpecPilot] VSIX packaging failed.
exit /b 1

:done
popd
endlocal
