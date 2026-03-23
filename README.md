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
3. frontend: React application.
4. backend: FastAPI application.
5. desktop-agent: local Windows service or tray app.
6. vscode-extension: workspace-aware VS Code extension.

## Documents In This Repo

1. docs/architecture/system-design.md: system design for the platform.
2. docs/architecture/mvp-roadmap.md: phased implementation plan.
3. docs/user-guide/test-project-winforms-usage.md: step-by-step user guide for planning changes to the Test_Project WinForms sample through the current frontend workflow.
4. docs/spec-templates/change-request-template.md: request intake template.
5. docs/spec-templates/impact-analysis-template.md: impact analysis template.
6. docs/spec-templates/change-spec-template.md: implementation-neutral change spec.
7. docs/spec-templates/validation-checklist-template.md: validation and acceptance checklist.
8. docs/spec-templates/gitlab-delivery-template.md: GitLab branch and merge request handoff template.

## Windows Scripts

The repository includes batch files under scripts/ for common local tasks.

1. scripts\install-deps.bat: create the Python virtual environment and install backend, desktop-agent, frontend, and extension dependencies.
2. scripts\run-backend.bat: start the FastAPI backend on port 8000.
3. scripts\run-frontend.bat: start the frontend on port 5173.
4. scripts\run-agent.bat: run the desktop agent once.
5. scripts\build-extension.bat: compile the VS Code extension.
6. scripts\build-extension-vsix.bat: package the VS Code extension as a local VSIX file.
7. scripts\install-extension-local.bat: install the packaged VSIX into local VS Code.
8. scripts\start-dev.bat: open backend and frontend in separate terminal windows.

## Quick Start On Windows

1. Run scripts\install-deps.bat once.
2. Run scripts\start-dev.bat to start backend and frontend.
3. Run scripts\build-extension.bat when you want to compile the VS Code extension.
4. Run scripts\build-extension-vsix.bat when you want to package the extension.
5. Run scripts\install-extension-local.bat when you want to install the extension into local VS Code.
6. Run scripts\run-agent.bat when you want to smoke test the desktop agent.

## VS Code Extension Packaging Notes

1. scripts\build-extension-vsix.bat writes the package to artifacts\specpilot-vscode-extension.vsix.
2. scripts\install-extension-local.bat uses the code CLI by default.
3. If the VS Code CLI is not on PATH, set SPEC_PILOT_CODE_COMMAND to the full executable path before running the installer.