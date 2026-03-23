@echo off
setlocal

set "PROFILE_ID=%~1"
if "%PROFILE_ID%"=="" set "PROFILE_ID=%SPEC_PILOT_AGENT_PROFILE%"

if "%PROFILE_ID%"=="" (
    echo [SpecPilot] Agent profile id is required. Example: scripts\run-agent-profile.bat test-project-winforms
    exit /b 1
)

set "SPEC_PILOT_AGENT_PROFILE=%PROFILE_ID%"
echo [SpecPilot] Selected agent profile: %SPEC_PILOT_AGENT_PROFILE%

call "%~dp0run-agent.bat"

endlocal