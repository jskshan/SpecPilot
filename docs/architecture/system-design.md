# SpecPilot System Design

## Goal

SpecPilot receives a natural-language change request from a user, dispatches it to a controlled local execution environment, and produces a structured specification package for a target C# repository hosted on GitLab.

## Why This Shape

There is no stable public API for an external web service to directly drive the built-in VS Code Plan agent as a remote service. The practical approach is to separate orchestration from local workspace execution:

1. Web platform owns task creation, visibility, and approvals.
2. Local desktop agent owns workspace access and execution safety.
3. VS Code extension owns repository-aware spec generation.

This avoids fragile UI automation and keeps repository edits inside the developer machine where VS Code and Git credentials already exist.

## Top-Level Components

### 1. React Frontend

Responsibilities:

1. Accept user change requests in a chat-like workflow.
2. Let the user choose a target project and repository binding.
3. Show task timeline, execution logs, generated files, and approval actions.
4. Preview generated specification documents.

Primary views:

1. Request composer
2. Task list
3. Task detail timeline
4. Spec artifact preview
5. Approval and delivery view

### 2. FastAPI Backend

Responsibilities:

1. Persist projects, tasks, artifacts, runs, and approvals.
2. Queue and dispatch work to a desktop agent.
3. Store execution events and artifact metadata.
4. Integrate with GitLab for branch, commit metadata, and later merge request creation.
5. Stream task events back to the frontend.

Suggested modules:

1. api/projects
2. api/tasks
3. api/artifacts
4. api/runs
5. services/orchestrator
6. services/dispatch
7. services/gitlab
8. services/artifact_store

### 3. Windows Desktop Agent

Responsibilities:

1. Poll or subscribe to assigned tasks.
2. Validate local repository binding and workspace availability.
3. Acquire repository-level execution lock.
4. Launch or reuse a VS Code workspace session.
5. Trigger the VS Code extension command that runs the spec workflow.
6. Report step-by-step execution events to the backend.

Local safety controls:

1. Allowed repository root list
2. Single-task lock per repository
3. Timeout and heartbeat handling
4. Crash recovery and rerun support

### 4. VS Code Extension

Responsibilities:

1. Receive a task payload from the desktop agent.
2. Load workspace context, instructions, prompt templates, and target paths.
3. Produce a structured specification package inside the repository.
4. Optionally create a branch and stage or commit generated files.
5. Emit structured execution events and artifact paths.

Key design constraint:

The extension should treat GitHub Copilot as an in-workspace planning assistant, not as a remote callable service. The workflow must remain robust even if the exact interactive Plan UI changes.

## Target Repository Assumptions For C# Projects

The first target repository is a C# codebase. The system should therefore capture and surface the following context when generating specs:

1. Solution and project structure such as .sln and .csproj layout.
2. Module boundaries and namespaces.
3. Public APIs, service contracts, and DTOs.
4. Entity and data-access impact.
5. Configuration impact such as appsettings or environment variables.
6. Test project locations and current test strategy.
7. Deployment or packaging implications if applicable.

## Task Lifecycle

Recommended task states:

1. Draft
2. Queued
3. Dispatching
4. RunningPlan
5. WritingArtifacts
6. ReviewPending
7. ApprovedForImplementation
8. Implementing
9. MergeRequestCreated
10. Failed
11. Cancelled

State transitions:

1. Draft -> Queued when the user submits a request.
2. Queued -> Dispatching when a desktop agent accepts the task.
3. Dispatching -> RunningPlan when the VS Code workflow starts.
4. RunningPlan -> WritingArtifacts when the plan is accepted and artifacts are being written.
5. WritingArtifacts -> ReviewPending when documents are complete and committed.
6. ReviewPending -> ApprovedForImplementation when a user approves the package.
7. ApprovedForImplementation -> Implementing when a later implementation workflow starts.
8. Implementing -> MergeRequestCreated when GitLab delivery is completed.
9. Any active state -> Failed on unrecoverable error.

## Data Model

### Project

Fields:

1. id
2. name
3. description
4. git_provider, fixed to GitLab in V1
5. gitlab_project_id
6. default_branch
7. repository_url
8. allowed_local_paths

### WorkspaceBinding

Fields:

1. id
2. project_id
3. machine_name
4. local_repo_path
5. vscode_workspace_path
6. active
7. last_heartbeat_at

### Task

Fields:

1. id
2. project_id
3. title
4. raw_request
5. normalized_request
6. target_branch
7. state
8. priority
9. created_at
10. approved_at
11. implementation_enabled

### ExecutionRun

Fields:

1. id
2. task_id
3. workspace_binding_id
4. started_at
5. finished_at
6. status
7. current_step
8. error_code
9. error_message

### Artifact

Fields:

1. id
2. task_id
3. kind
4. repo_relative_path
5. content_hash
6. generated_at
7. git_commit_sha

### ApprovalAction

Fields:

1. id
2. task_id
3. action
4. comment
5. actor_name
6. created_at

Even without authentication in V1, keep room for created_by and approved_by identifiers so later migration is straightforward.

## Generated Spec Package

For each request, the extension should generate a spec package under a deterministic path, for example:

1. specs/changes/<task-id>/01-change-request.md
2. specs/changes/<task-id>/02-impact-analysis.md
3. specs/changes/<task-id>/03-change-spec.md
4. specs/changes/<task-id>/04-validation-checklist.md
5. specs/changes/<task-id>/05-gitlab-delivery.md

The package should stay implementation-neutral until explicit approval is granted.

## GitLab Delivery Strategy

V1 recommendation:

1. Create a branch for each task.
2. Commit only generated spec artifacts.
3. Return branch name and commit SHA to the platform.
4. Defer merge request creation to a second milestone unless the GitLab API integration is already stable.

Branch naming example:

1. spec/task-000123-user-profile-audit

Commit message example:

1. docs(spec): add change package for task-000123

## Security And Operational Guardrails

Even as an internal tool, enforce these controls:

1. Repository allowlist
2. Local path allowlist
3. Single-run lock per repository
4. Prompt and artifact audit log
5. Explicit approval gate before implementation or GitLab merge request creation
6. Redaction for secrets found in logs or generated context
7. Step timeout and cancellation support

## Recommended API Surface

### Frontend to Backend

1. POST /projects
2. GET /projects
3. POST /tasks
4. GET /tasks
5. GET /tasks/{taskId}
6. POST /tasks/{taskId}/approve
7. POST /tasks/{taskId}/reject
8. GET /tasks/{taskId}/artifacts
9. GET /events/stream

### Backend to Desktop Agent

1. POST /agent/heartbeat
2. POST /agent/poll
3. POST /agent/runs/{runId}/events
4. POST /agent/runs/{runId}/complete
5. POST /agent/runs/{runId}/fail

## MVP Success Criteria

The first release is successful when:

1. A user can submit a change request in the web UI.
2. A bound Windows machine can pick up the task.
3. The target C# repository receives a complete spec package.
4. The spec package is committed to a GitLab branch.
5. The frontend shows execution history and generated artifacts.
6. The user can approve or reject the package.