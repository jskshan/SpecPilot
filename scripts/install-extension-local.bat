@echo off
setlocal

set "ROOT_DIR=%~dp0.."
set "ARTIFACTS_DIR=%ROOT_DIR%\artifacts"
set "VSIX_PATH=%ARTIFACTS_DIR%\specpilot-vscode-extension.vsix"

if "%SPEC_PILOT_CODE_COMMAND%"=="" set "SPEC_PILOT_CODE_COMMAND=code"
set "RESOLVED_CODE_COMMAND=%SPEC_PILOT_CODE_COMMAND%"

pushd "%ROOT_DIR%"

where "%RESOLVED_CODE_COMMAND%" >nul 2>nul
if errorlevel 1 (
    if exist "%LocalAppData%\Programs\Microsoft VS Code\bin\code.cmd" (
        set "RESOLVED_CODE_COMMAND=%LocalAppData%\Programs\Microsoft VS Code\bin\code.cmd"
    ) else (
        echo [SpecPilot] VS Code CLI not found: %SPEC_PILOT_CODE_COMMAND%
        echo [SpecPilot] Set SPEC_PILOT_CODE_COMMAND to your code executable path and try again.
        exit /b 1
    )
)

if not exist "%VSIX_PATH%" (
    echo [SpecPilot] VSIX not found. Building it first...
    call scripts\build-extension-vsix.bat
    if errorlevel 1 goto :error
)

echo [SpecPilot] Installing VSIX into local VS Code...
call "%RESOLVED_CODE_COMMAND%" --install-extension "%VSIX_PATH%" --force
if errorlevel 1 goto :error

echo [SpecPilot] Extension installed successfully.
goto :done

:error
echo [SpecPilot] Local extension installation failed.
exit /b 1

:done
popd
endlocal
