# SpecPilot

SpecPilot is a web platform for collecting change requests, dispatching them to a local VS Code agent workflow, and generating Specification-Driven Development artifacts for a target repository before implementation begins.

## Current Target

- Git provider: GitLab
- First target repository type: C# project
- Delivery style: chat-driven requirement intake, spec generation first, implementation and merge request later

## Core Architecture

The platform is split into four parts:

1. React frontend for chat input, task tracking, and spec review.
2. FastAPI backend for orchestration, task lifecycle, artifact indexing, and GitLab integration.
3. Windows desktop agent for binding a local machine, target repo, and VS Code workspace.
4. VS Code extension for generating spec documents inside the target repository with project-aware context.

## Recommended V1 Scope

1. Create a change request from a chat-style UI.
2. Queue and dispatch the request to a local Windows agent.
3. Generate a spec package in the target C# repository.
4. Commit the spec package to a GitLab branch.
5. Review the generated artifacts in the web UI.
6. Optionally approve the task for a later implementation phase.

## Suggested Repository Layout

1. docs/architecture: architecture and technical design documents.
2. docs/spec-templates: spec-driven templates for generated artifacts.
3. config/agent-profiles.json: formal registry for fixed project bindings and desktop-agent runtime defaults.
4. frontend: React application.
5. backend: FastAPI application.
6. desktop-agent: local Windows service or tray app.
7. vscode-extension: workspace-aware VS Code extension.

## Documents In This Repo

1. docs/architecture/system-design.md: system design for the platform.
2. docs/architecture/mvp-roadmap.md: phased implementation plan.
3. docs/architecture/llm-spec-generation.md: minimal-change LLM generation design that preserves extension scanning and moves markdown generation into the desktop-agent.
4. docs/README.md: documentation index.
5. docs/user-guide/test-project-winforms-usage.md: step-by-step user guide for planning changes to the Test_Project WinForms sample through the current frontend workflow.
6. config/agent-profiles.json: profile registry used by backend startup seeding and desktop-agent profile selection.
7. docs/spec-templates/change-request-template.md: request intake template.
8. docs/spec-templates/impact-analysis-template.md: impact analysis template.
9. docs/spec-templates/change-spec-template.md: implementation-neutral change spec.
10. docs/spec-templates/validation-checklist-template.md: validation and acceptance checklist.
11. docs/spec-templates/gitlab-delivery-template.md: GitLab branch and merge request handoff template.

## Windows Scripts

The repository includes batch files under scripts/ for common local tasks.

1. scripts\install-deps.bat: create the Python virtual environment and install backend, desktop-agent, frontend, and extension dependencies.
2. scripts\run-backend.bat: start the FastAPI backend on port 8000.
3. scripts\run-frontend.bat: start the frontend on port 5173.
4. scripts\run-agent.bat: run the desktop agent once with the selected profile.
5. scripts\run-agent-profile.bat: resolve a named agent profile and run the desktop agent with that profile.
6. scripts\run-agent-profile-debug.bat: force one-shot mode and print the resolved VS Code launch parameters for reject/debug analysis.
7. scripts\run-agent-test-project.bat: compatibility wrapper for the test-project-winforms profile.
8. scripts\build-extension.bat: compile the VS Code extension.
9. scripts\build-extension-vsix.bat: package the VS Code extension as a local VSIX file.
10. scripts\install-extension-local.bat: install the packaged VSIX into local VS Code.
11. scripts\start-dev.bat: open backend, frontend, and the default agent profile in separate terminal windows.

## Quick Start On Windows

1. Run scripts\install-deps.bat once.
2. Run scripts\start-dev.bat to start backend and frontend. You can also use scripts\start-dev.bat normal, scripts\start-dev.bat minimized, or scripts\start-dev.bat hidden to control how the agent-launched VS Code window is shown.
3. Set SPEC_PILOT_AGENT_PROFILE if you want to switch to a non-default fixed project profile.
4. Run scripts\build-extension.bat when you want to compile the VS Code extension.
5. Run scripts\build-extension-vsix.bat when you want to package the extension.
6. Run scripts\install-extension-local.bat when you want to install the extension into local VS Code.
7. Run scripts\run-agent-profile.bat <profile-id> when you want to smoke test a specific desktop-agent profile.
8. Run scripts\run-agent-profile-debug.bat <profile-id> when you need the exact VS Code launch command and bridge paths for debugging. The debug launcher pauses before closing by default.
9. If you want machine-local settings without committing secrets, copy config\local-runtime-overrides.example.json to config\local-runtime-overrides.json and place values like SPEC_PILOT_LLM_API_KEY there. Environment variables still take priority over the local override file.

## VS Code Extension Packaging Notes

1. scripts\build-extension-vsix.bat writes the package to artifacts\specpilot-vscode-extension.vsix.
2. scripts\install-extension-local.bat uses the code CLI by default.
3. If the VS Code CLI is not on PATH, set SPEC_PILOT_CODE_COMMAND to the full executable path before running the installer.
4. The desktop-agent now prefers launching the GUI executable and will auto-resolve code.cmd to Code.exe when possible to avoid Windows file-handle conflicts around debug.log.
5. The desktop-agent supports SPEC_PILOT_VSCODE_WINDOW_MODE. The current default profile uses hidden so task execution tries to keep the VS Code automation window out of view.
6. scripts\start-dev.bat also accepts normal, minimized, or hidden as its first argument and forwards that mode to the auto-started agent.
7. The desktop-agent now defaults to an OpenAI-compatible local endpoint at http://llm.emc.com.tw:4000/v1 with model gpt-oss:120b, temperature 0.7, and max tokens 1000. Set SPEC_PILOT_LLM_API_KEY before running the agent so llm mode can be used without falling back to templates.
8. The desktop-agent also supports a local untracked override file at config\local-runtime-overrides.json. Use it for machine-specific secrets or overrides when you do not want to rely only on Windows environment variables. Explicit environment variables override values from that file.