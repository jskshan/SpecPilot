# SpecPilot MVP Roadmap

## Milestone 1: Spec Generation Pipeline

Objective:

Build a vertical slice that turns a user request into a committed spec package in a C# GitLab repository.

Deliverables:

1. React request form with task list.
2. FastAPI task orchestration service.
3. Windows desktop agent with repository lock.
4. VS Code extension command for spec package generation.
5. GitLab branch and commit integration.

Out of scope:

1. Authentication
2. Multi-machine scheduling
3. Automatic implementation edits
4. Automatic merge request creation

## Milestone 2: Review And Approval Loop

Objective:

Make the generated spec package reviewable and operationally safe.

Deliverables:

1. Artifact preview in web UI.
2. Approval and rejection actions.
3. Audit trail and run logs.
4. Retry and cancellation behavior.

## Milestone 3: Implementation Handoff

Objective:

Allow an approved spec package to hand off into a controlled implementation workflow.

Deliverables:

1. Approved spec to implementation trigger.
2. Optional code-generation workflow in VS Code.
3. Optional GitLab merge request creation.

## Recommended Build Order

1. Define backend schemas and task lifecycle.
2. Build desktop agent and repository binding.
3. Build VS Code extension command and artifact writer.
4. Build GitLab branch and commit support.
5. Build frontend task views and artifact preview.
6. Add approval loop.

## Testing Strategy

1. Contract tests for backend and desktop agent payloads.
2. Local integration test against a sample C# repository.
3. Concurrency test for same-repo locking.
4. GitLab smoke test for branch creation and commit metadata.