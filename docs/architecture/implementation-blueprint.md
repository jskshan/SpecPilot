# Implementation Blueprint

## Recommended Tech Stack

### Frontend

1. React
2. TypeScript
3. Vite
4. TanStack Query for server state
5. Zustand or simple React context for UI session state
6. Markdown renderer for artifact preview

### Backend

1. FastAPI
2. Pydantic
3. SQLAlchemy or SQLModel
4. PostgreSQL for persistent task and artifact metadata
5. Server-Sent Events or WebSocket for run updates
6. GitLab REST API client

### Desktop Agent

1. Python
2. FastAPI client or httpx
3. File lock or OS-level lock for per-repo execution guard
4. Windows service or tray-hosted background process

### VS Code Extension

1. TypeScript
2. Commands exposed through package.json
3. Prompt templates and instruction files stored with the extension or injected into target repo conventions

## Proposed Project Structure

1. frontend/src/app
2. frontend/src/features/chat
3. frontend/src/features/tasks
4. frontend/src/features/artifacts
5. frontend/src/lib/api
6. backend/app/api
7. backend/app/models
8. backend/app/schemas
9. backend/app/services
10. backend/app/events
11. desktop-agent/src
12. vscode-extension/src

## Backend MVP Modules

### api/projects

Endpoints:

1. Create project
2. List projects
3. List workspace bindings

### api/tasks

Endpoints:

1. Create task
2. List tasks
3. Get task detail
4. Approve task
5. Reject task

### api/agent

Endpoints:

1. Agent heartbeat
2. Agent poll next task
3. Run event ingestion
4. Run completion
5. Run failure

### services/orchestrator

Responsibilities:

1. Normalize request payload.
2. Create task and initial run record.
3. Move task through lifecycle transitions.

### services/gitlab

Responsibilities:

1. Resolve GitLab project metadata.
2. Create branch if missing.
3. Store commit or merge request metadata.

### services/artifact_store

Responsibilities:

1. Persist artifact metadata.
2. Index generated files.
3. Provide preview data to frontend.

## Desktop Agent MVP Modules

### agent_service

Responsibilities:

1. Poll tasks from backend.
2. Reserve and execute tasks.
3. Send periodic heartbeat.

### repo_guard

Responsibilities:

1. Validate local path against allowlist.
2. Check git working tree safety rules.
3. Acquire per-repo lock.

### vscode_bridge

Responsibilities:

1. Launch or reuse VS Code workspace.
2. Pass task payload into the extension command.
3. Monitor command completion.

### event_reporter

Responsibilities:

1. Send structured progress messages.
2. Send artifact metadata.
3. Send final status.

## VS Code Extension MVP Modules

### command: specpilot.runSpecTask

Input:

1. Task ID
2. Repo path
3. Branch name
4. Raw request
5. Normalized request
6. Output directory

Responsibilities:

1. Load workspace context.
2. Identify relevant C# solution and project files.
3. Generate the spec package documents.
4. Write artifacts to the output directory.
5. Optionally run git add and commit via a controlled command.

### context collector

Responsibilities:

1. Find .sln files.
2. Find relevant .csproj files.
3. Summarize module and test structure.
4. Capture existing API and config touchpoints.

### artifact writer

Responsibilities:

1. Create deterministic file names.
2. Write markdown artifacts.
3. Return paths and content hashes.

## Frontend MVP Screens

### Request Composer

Fields:

1. Project selector
2. Request title
3. Change request body
4. Optional branch hint
5. Submit action

### Task List

Columns:

1. Task ID
2. Title
3. Project
4. State
5. Updated time

### Task Detail

Sections:

1. Original request
2. Run timeline
3. Artifact list
4. Approval actions

### Artifact Preview

Capabilities:

1. Markdown preview
2. File switching
3. Copy path
4. Show commit SHA and branch metadata

## Event Schema

Each desktop agent event should include:

1. run_id
2. task_id
3. timestamp
4. level
5. step
6. message
7. payload

Suggested steps:

1. validate_workspace
2. checkout_branch
3. collect_context
4. plan_request
5. write_artifacts
6. git_commit
7. publish_result

## Suggested Development Sequence

1. Build backend schemas and task lifecycle first.
2. Build the desktop agent next so task dispatch is real, not mocked.
3. Build the VS Code extension command with file output only.
4. Add git branch and commit support.
5. Build the frontend against real backend endpoints.
6. Add approval flow after artifacts are viewable.

## Practical MVP Shortcut

If you want to shorten time to first demo:

1. Start with one fixed GitLab project.
2. Start with one fixed workspace binding.
3. Skip authentication.
4. Skip merge request creation.
5. Support one task at a time per repository.

This removes most of the orchestration complexity while preserving the core product value.