# LLM Spec Generation

## Purpose

This document describes the minimal-change implementation for replacing template-only spec generation with an LLM-assisted path while keeping the existing VS Code extension scan workflow.

## Design Goal

1. Keep the current C# and WinForms workspace scan inside the VS Code extension.
2. Move markdown artifact generation to the desktop-agent when LLM mode is enabled.
3. Preserve current backend task, artifact sync, and frontend display contracts as much as possible.
4. Allow a safe fallback to template generation when the LLM call fails.

## Current Modes

### template

1. The extension scans the repo.
2. The extension generates artifact files using the existing template logic.
3. The desktop-agent reads those files and syncs them back to the backend.

### llm

1. The extension scans the repo.
2. The extension returns scan data and scan summary without writing markdown artifacts.
3. The desktop-agent calls an OpenAI-compatible Chat Completions API.
4. The desktop-agent writes the returned markdown artifacts into the target repo.
5. The desktop-agent syncs those artifact contents back to the backend.
6. If the LLM call fails and fallback is enabled, the desktop-agent generates simplified template artifacts instead.

## Runtime Settings

### Required for llm mode

1. SPEC_PILOT_SPEC_GENERATOR_MODE=llm
2. SPEC_PILOT_LLM_API_KEY=<provider key>
3. SPEC_PILOT_LLM_MODEL=<model id>

### Optional

1. SPEC_PILOT_LLM_BASE_URL=https://api.openai.com/v1
2. SPEC_PILOT_LLM_TEMPERATURE=0.7
3. SPEC_PILOT_LLM_MAX_TOKENS=1000
4. SPEC_PILOT_LLM_TIMEOUT_SECONDS=30
5. SPEC_PILOT_LLM_TEMPLATE_FALLBACK=1

## Modified Boundaries

1. vscode-extension/src/commands/runSpecTask.ts
   The extension always returns scan data and scan summary. In template mode it still writes repo files. In llm mode it skips artifact file generation.
2. desktop-agent/src/vscode_bridge.py
   The bridge now reads scan data from the result payload in addition to any template artifacts.
3. desktop-agent/src/agent_service.py
   The agent selects template or llm generation mode and writes the final artifact files into the target repo before syncing backend content.
4. desktop-agent/src/llm_spec_generator.py
   Contains the OpenAI-compatible LLM call, prompt assembly, output validation, repo file writing, and template fallback helpers.

## Diagnostics

Task diagnostics can now include:

1. generator_mode
2. llm_generation_attempted
3. llm_model_used
4. llm_temperature
5. llm_max_tokens
6. llm_status
7. llm_error_message
8. output_directory

## Prompt And Output Conventions

The desktop-agent LLM generator now applies stricter output controls:

1. Each artifact kind maps to a fixed H1 title.
2. Each artifact kind has a required list of H2 section titles aligned to the files under docs/spec-templates/.
3. The prompt explicitly tells the model not to invent unsupported files, services, APIs, or tests.
4. The agent normalizes markdown output to reduce Unicode punctuation drift and to append missing required sections with TODO markers instead of silently accepting malformed output.
5. The response contract remains JSON-only with the shape { artifacts: [{ kind, content }] }.

## Verification

1. In template mode, the current end-to-end workflow should still generate five artifacts and reach ReviewPending.
2. In llm mode, the extension should still scan the repo and return scanSummary, while the desktop-agent should generate and write the five markdown artifacts.
3. When an invalid or missing API key is used with fallback enabled, diagnostics should show llm_status=fallback and artifacts should still be available.