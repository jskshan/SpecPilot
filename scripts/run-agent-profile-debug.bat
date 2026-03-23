@echo off
setlocal

set "PROFILE_ID=%~1"
if "%PROFILE_ID%"=="" set "PROFILE_ID=%SPEC_PILOT_AGENT_PROFILE%"

if "%PROFILE_ID%"=="" (
    echo [SpecPilot] Agent profile id is required. Example: scripts\run-agent-profile-debug.bat test-project-winforms
    exit /b 1
)

set "SPEC_PILOT_AGENT_PROFILE=%PROFILE_ID%"
set "SPEC_PILOT_AGENT_MODE=once"
set "SPEC_PILOT_DEBUG_VSCODE_LAUNCH=1"

echo [SpecPilot] Debug mode enabled for profile: %SPEC_PILOT_AGENT_PROFILE%
echo [SpecPilot] Agent mode forced to one-shot for easier failure inspection.
echo [SpecPilot] This debug launcher will pause before closing so you can read the output.
echo [SpecPilot] Set SPEC_PILOT_DEBUG_NO_PAUSE=1 if you want it to exit immediately.
echo.

call "%~dp0run-agent.bat"
set "EXIT_CODE=%ERRORLEVEL%"

echo.
echo [SpecPilot] Debug run finished with exit code: %EXIT_CODE%

if not "%SPEC_PILOT_DEBUG_NO_PAUSE%"=="1" (
    echo [SpecPilot] Press any key to close this window...
    pause >nul
)

endlocal & exit /b %EXIT_CODE%