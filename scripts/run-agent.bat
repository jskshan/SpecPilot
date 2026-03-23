@echo off
setlocal

set "ROOT_DIR=%~dp0.."
if "%SPEC_PILOT_API_BASE_URL%"=="" set "SPEC_PILOT_API_BASE_URL=http://127.0.0.1:8000"
if "%SPEC_PILOT_AGENT_PROFILE%"=="" set "SPEC_PILOT_AGENT_PROFILE=test-project-winforms"
if "%SPEC_PILOT_SPEC_GENERATOR_MODE%"=="" set "SPEC_PILOT_SPEC_GENERATOR_MODE=llm"
if "%SPEC_PILOT_LLM_PROVIDER%"=="" set "SPEC_PILOT_LLM_PROVIDER=openai"
if "%SPEC_PILOT_LLM_BASE_URL%"=="" set "SPEC_PILOT_LLM_BASE_URL=http://llm.emc.com.tw:4000/v1"
if "%SPEC_PILOT_LLM_MODEL%"=="" set "SPEC_PILOT_LLM_MODEL=gpt-oss:120b"
if "%SPEC_PILOT_LLM_TEMPERATURE%"=="" set "SPEC_PILOT_LLM_TEMPERATURE=0.7"
if "%SPEC_PILOT_LLM_MAX_TOKENS%"=="" set "SPEC_PILOT_LLM_MAX_TOKENS=1000"
if "%SPEC_PILOT_LLM_TIMEOUT_SECONDS%"=="" set "SPEC_PILOT_LLM_TIMEOUT_SECONDS=60"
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

if exist "config\local-runtime-overrides.json" (
    echo [SpecPilot] Local runtime override file detected: config\local-runtime-overrides.json
)

if not exist ".venv\Scripts\python.exe" (
    echo [SpecPilot] Python environment not found. Run scripts\install-deps.bat first.
    exit /b 1
)

echo [SpecPilot] Running desktop agent once...
echo [SpecPilot] API base URL: %SPEC_PILOT_API_BASE_URL%
echo [SpecPilot] Agent profile: %SPEC_PILOT_AGENT_PROFILE%
echo [SpecPilot] Code command: %SPEC_PILOT_CODE_COMMAND%
if not "%SPEC_PILOT_VSCODE_WINDOW_MODE%"=="" echo [SpecPilot] VS Code window mode: %SPEC_PILOT_VSCODE_WINDOW_MODE%
if not "%SPEC_PILOT_SPEC_GENERATOR_MODE%"=="" echo [SpecPilot] Spec generator mode: %SPEC_PILOT_SPEC_GENERATOR_MODE%
if not "%SPEC_PILOT_LLM_PROVIDER%"=="" echo [SpecPilot] LLM provider: %SPEC_PILOT_LLM_PROVIDER%
if not "%SPEC_PILOT_LLM_BASE_URL%"=="" echo [SpecPilot] LLM base URL: %SPEC_PILOT_LLM_BASE_URL%
if not "%SPEC_PILOT_LLM_MODEL%"=="" echo [SpecPilot] LLM model: %SPEC_PILOT_LLM_MODEL%
if not "%SPEC_PILOT_LLM_TEMPERATURE%"=="" echo [SpecPilot] LLM temperature: %SPEC_PILOT_LLM_TEMPERATURE%
if not "%SPEC_PILOT_LLM_MAX_TOKENS%"=="" echo [SpecPilot] LLM max tokens: %SPEC_PILOT_LLM_MAX_TOKENS%
if "%SPEC_PILOT_LLM_API_KEY%"=="" echo [SpecPilot] LLM API key: not set in environment ^(local override file or template fallback may be used^)
echo [SpecPilot] Extension dev path: %SPEC_PILOT_EXTENSION_DEV_PATH%
call ".venv\Scripts\python.exe" ".\desktop-agent\src\main.py"

popd
endlocal
