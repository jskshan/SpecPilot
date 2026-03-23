@echo off
setlocal

set "ROOT_DIR=%~dp0.."
if "%SPEC_PILOT_API_BASE_URL%"=="" set "SPEC_PILOT_API_BASE_URL=http://127.0.0.1:8000"
if "%SPEC_PILOT_AGENT_PROFILE%"=="" set "SPEC_PILOT_AGENT_PROFILE=test-project-winforms"
if "%SPEC_PILOT_CODE_COMMAND%"=="" (
    if exist "%LocalAppData%\Programs\Microsoft VS Code\Code.exe" (
        set "SPEC_PILOT_CODE_COMMAND=%LocalAppData%\Programs\Microsoft VS Code\Code.exe"
    ) else if exist "%ProgramFiles%\Microsoft VS Code\Code.exe" (
        set "SPEC_PILOT_CODE_COMMAND=%ProgramFiles%\Microsoft VS Code\Code.exe"
    ) else if exist "%ProgramFiles(x86)%\Microsoft VS Code\Code.exe" (
        set "SPEC_PILOT_CODE_COMMAND=%ProgramFiles(x86)%\Microsoft VS Code\Code.exe"
    ) else (
        set "SPEC_PILOT_CODE_COMMAND=code"
    )
)
if "%SPEC_PILOT_EXTENSION_DEV_PATH%"=="" set "SPEC_PILOT_EXTENSION_DEV_PATH=%ROOT_DIR%\vscode-extension"

pushd "%ROOT_DIR%"

if not exist ".venv\Scripts\python.exe" (
    echo [SpecPilot] Python environment not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Running desktop agent once...
echo [SpecPilot] API base URL: %SPEC_PILOT_API_BASE_URL%
echo [SpecPilot] Agent profile: %SPEC_PILOT_AGENT_PROFILE%
echo [SpecPilot] Code command: %SPEC_PILOT_CODE_COMMAND%
if not "%SPEC_PILOT_VSCODE_WINDOW_MODE%"=="" echo [SpecPilot] VS Code window mode: %SPEC_PILOT_VSCODE_WINDOW_MODE%
echo [SpecPilot] Extension dev path: %SPEC_PILOT_EXTENSION_DEV_PATH%
call ".venv\Scripts\python.exe" ".\desktop-agent\src\main.py"

popd
endlocal
