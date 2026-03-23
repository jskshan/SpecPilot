from __future__ import annotations

import json
from pathlib import Path
import re
import unicodedata

import httpx

ARTIFACT_SPECS: list[tuple[str, str]] = [
    ("change-request", "01-change-request.md"),
    ("impact-analysis", "02-impact-analysis.md"),
    ("change-spec", "03-change-spec.md"),
    ("validation-checklist", "04-validation-checklist.md"),
    ("gitlab-delivery", "05-gitlab-delivery.md"),
]

ARTIFACT_TITLES: dict[str, str] = {
    "change-request": "Change Request",
    "impact-analysis": "Impact Analysis",
    "change-spec": "Change Spec",
    "validation-checklist": "Validation Checklist",
    "gitlab-delivery": "GitLab Delivery",
}

REQUIRED_SECTIONS: dict[str, list[str]] = {
    "change-request": [
        "Document Metadata",
        "Original User Request",
        "Normalized Request Summary",
        "Business Goal",
        "Requested Change Scope",
        "Constraints",
        "Known Context",
        "Open Questions",
        "Out Of Scope",
    ],
    "impact-analysis": [
        "Scope Summary",
        "Affected C# Solution Areas",
        "Dependency Impact",
        "API And Contract Impact",
        "Data Impact",
        "Configuration Impact",
        "Security Impact",
        "Operational Impact",
        "Test Impact",
        "Risks",
        "Unknowns",
    ],
    "change-spec": [
        "Objective",
        "Functional Requirements",
        "Non-Functional Requirements",
        "Proposed Design",
        "Affected Components",
        "Interface Changes",
        "Data And Persistence Changes",
        "Validation Rules",
        "Error Handling",
        "Logging And Observability",
        "Backward Compatibility",
        "Implementation Notes",
        "Explicit Non-Goals",
    ],
    "validation-checklist": [
        "Review Checklist",
        "Acceptance Checks",
        "Implementation Readiness",
        "Reviewer Notes",
    ],
    "gitlab-delivery": [
        "Delivery Metadata",
        "Artifact Summary",
        "Commit Summary",
        "Suggested Merge Request Title",
        "Suggested Merge Request Description",
        "Handoff Decision",
    ],
}

SECTION_GUIDANCE: dict[str, dict[str, str]] = {
    "change-request": {
        "Business Goal": "State the business or user outcome in one or two sentences.",
        "Requested Change Scope": "List only changes explicitly supported by the request and repository scan.",
        "Constraints": "Include repository style, legacy desktop limitations, compatibility constraints, and missing assumptions.",
        "Known Context": "Mention discovered projects, forms, designer files, settings files, and solution paths relevant to the request.",
        "Open Questions": "List uncertainties that need confirmation before implementation.",
        "Out Of Scope": "List changes that must not be assumed from the request.",
    },
    "impact-analysis": {
        "Affected C# Solution Areas": "Use concrete repository paths, project names, forms, designers, settings, namespaces, and hotspots from the scan.",
        "Dependency Impact": "Discuss internal project references and package/config dependencies only when supported by the scan.",
        "API And Contract Impact": "State none explicitly if there is no API/contract signal in the scan.",
        "Test Impact": "Prefer concrete manual validation for WinForms if no test project exists.",
        "Risks": "Keep risks specific, technical, and bounded to this repository.",
    },
    "change-spec": {
        "Functional Requirements": "Describe target behavior without code-level implementation instructions unless a UI event binding or config field is essential to explain scope.",
        "Proposed Design": "Describe component-level design using discovered files and modules. Avoid inventing repositories, tests, or services not supported by the scan.",
        "Affected Components": "List only components that plausibly exist based on the scan.",
        "Implementation Notes": "Include sequencing notes and repository-specific cautions for legacy WinForms when relevant.",
        "Explicit Non-Goals": "Be conservative and exclude speculative enhancements.",
    },
    "validation-checklist": {
        "Implementation Readiness": "End with a clear readiness status plus why.",
        "Reviewer Notes": "Include concise follow-up checks rather than generic filler.",
    },
    "gitlab-delivery": {
        "Artifact Summary": "List all five artifact paths under specs/changes/<task-id>/.",
        "Commit Summary": "Describe only documentation/spec changes, not implementation changes.",
        "Suggested Merge Request Description": "Use short subsections and keep content aligned with the generated artifacts.",
        "Handoff Decision": "Choose the most likely current state and keep alternatives listed as review options.",
    },
}


def build_template_artifacts(task: dict[str, object], scan_data: dict[str, object] | None = None) -> list[dict[str, str]]:
    # 中文註解：LLM 模式尚未穩定或金鑰不可用時，這個 fallback 會用簡化模板補回五份 artifact，避免整條流程完全失效。
    task_id = str(task.get("id") or "task-unknown")
    title = str(task.get("title") or "Untitled change request")
    raw_request = str(task.get("raw_request") or "No request supplied.")
    target_branch = str(task.get("target_branch") or f"spec/{task_id}")
    scan_summary = ((scan_data or {}).get("scanSummary") or {}) if isinstance(scan_data, dict) else {}

    primary_projects = scan_summary.get("primaryProjectPaths") or []
    config_files = scan_summary.get("configFiles") or []
    legacy_projects = scan_summary.get("legacyDesktopProjectPaths") or []

    content_by_kind = {
        "change-request": "\n".join(
            [
                "# Change Request",
                "",
                "## Document Metadata",
                "",
                f"- Task ID: {task_id}",
                f"- Title: {title}",
                f"- Target Branch: {target_branch}",
                "",
                "## Original User Request",
                "",
                raw_request,
                "",
                "## Normalized Request Summary",
                "",
                title,
            ]
        ),
        "impact-analysis": "\n".join(
            [
                "# Impact Analysis",
                "",
                "## Scope Summary",
                "",
                f"Assess the impact of '{title}' against the discovered repository structure.",
                "",
                "## Primary Projects",
                "",
                *([f"- {item}" for item in primary_projects] or ["- No primary projects identified."]),
                "",
                "## Configuration Files",
                "",
                *([f"- {item}" for item in config_files] or ["- No configuration files identified."]),
            ]
        ),
        "change-spec": "\n".join(
            [
                "# Change Spec",
                "",
                "## Objective",
                "",
                f"Produce an implementation-ready change plan for '{title}'.",
                "",
                "## Functional Requirements",
                "",
                "1. Preserve the original request intent.",
                "2. Identify impacted C# projects before implementation.",
                "3. Capture validation and rollout considerations.",
                "",
                "## Legacy Desktop Considerations",
                "",
                *([f"- {item}" for item in legacy_projects] or ["- No legacy desktop projects identified."]),
            ]
        ),
        "validation-checklist": "\n".join(
            [
                "# Validation Checklist",
                "",
                "- Original request preserved",
                "- Project scope reviewed",
                "- Config impact reviewed",
                "- Manual validation plan prepared if automated tests are absent",
                f"- Target branch confirmed: {target_branch}",
            ]
        ),
        "gitlab-delivery": "\n".join(
            [
                "# GitLab Delivery",
                "",
                f"- Task ID: {task_id}",
                f"- Source Branch: {target_branch}",
                "- Delivery Status: Draft",
                "",
                "## Artifact Summary",
                "",
                *[f"1. specs/changes/{task_id}/{filename}" if index == 0 else f"{index + 1}. specs/changes/{task_id}/{filename}" for index, (_, filename) in enumerate(ARTIFACT_SPECS)],
            ]
        ),
    }

    return [
        {"kind": kind, "content": content_by_kind[kind]}
        for kind, _filename in ARTIFACT_SPECS
    ]


def write_artifacts_to_repo(repo_path: str, task_id: str, artifacts: list[dict[str, str]]) -> str:
    # 中文註解：無論使用 template 還是 LLM，最後都由 agent 以同一份 kind/filename 對應寫回 target repo，保持 backend 與 repo 內容一致。
    output_directory = Path(repo_path) / "specs" / "changes" / task_id
    output_directory.mkdir(parents=True, exist_ok=True)
    filename_by_kind = {kind: filename for kind, filename in ARTIFACT_SPECS}

    for artifact in artifacts:
        kind = artifact.get("kind")
        content = artifact.get("content")
        if not isinstance(kind, str) or not isinstance(content, str):
            continue
        filename = filename_by_kind.get(kind)
        if filename is None:
            continue
        (output_directory / filename).write_text(content, encoding="utf8")

    return str(output_directory)


def _trim_json_content(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3:
            stripped = "\n".join(lines[1:-1]).strip()
    return stripped


def _sanitize_markdown(content: str) -> str:
    sanitized = unicodedata.normalize("NFKC", content)
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for source, target in replacements.items():
        sanitized = sanitized.replace(source, target)

    sanitized = sanitized.replace("\r\n", "\n").replace("\r", "\n")
    sanitized = re.sub(r"\n{3,}", "\n\n", sanitized).strip()
    return sanitized


def _ensure_heading(content: str, title: str) -> str:
    stripped = content.lstrip()
    expected_heading = f"# {title}"
    if stripped.startswith("# "):
        return content
    return f"{expected_heading}\n\n{content}".strip()


def _ensure_required_sections(kind: str, content: str) -> str:
    normalized = content
    existing_sections = {match.group(1).strip().lower() for match in re.finditer(r"^##\s+(.+)$", normalized, flags=re.MULTILINE)}

    missing_blocks: list[str] = []
    for section in REQUIRED_SECTIONS.get(kind, []):
        if section.lower() in existing_sections:
            continue
        missing_blocks.append(f"## {section}\n\nTODO: Fill this section using the repository scan and user request.")

    if not missing_blocks:
        return normalized

    return f"{normalized}\n\n" + "\n\n".join(missing_blocks)


def _normalize_markdown_artifact(kind: str, content: str) -> str:
    title = ARTIFACT_TITLES[kind]
    normalized = _sanitize_markdown(content)
    normalized = _ensure_heading(normalized, title)
    normalized = _ensure_required_sections(kind, normalized)
    return normalized.strip() + "\n"


def _build_artifact_contract() -> list[dict[str, object]]:
    return [
        {
            "kind": kind,
            "title": ARTIFACT_TITLES[kind],
            "required_sections": REQUIRED_SECTIONS[kind],
            "section_guidance": SECTION_GUIDANCE.get(kind, {}),
            "format_rules": [
                "Use Markdown only.",
                "Start with a single H1 matching the artifact title.",
                "Use the required H2 section titles exactly as provided.",
                "Prefer concrete repository paths and discovered modules over generic placeholders.",
                "Do not invent source files, classes, APIs, or tests unless they are explicitly supported by the scan or clearly marked as proposed follow-up work.",
                "Keep tone implementation-ready and reviewable.",
            ],
        }
        for kind, _filename in ARTIFACT_SPECS
    ]


def _build_messages(task: dict[str, object], scan_data: dict[str, object]) -> list[dict[str, str]]:
    # 中文註解：prompt 只攜帶需求與掃描摘要，不直接送出完整原始碼，避免 token 浪費並降低模型回應不穩定性。
    task_id = str(task.get("id") or "task-unknown")
    title = str(task.get("title") or "Untitled change request")
    raw_request = str(task.get("raw_request") or "No request supplied.")
    target_branch = str(task.get("target_branch") or f"spec/{task_id}")
    scan = scan_data.get("scan") if isinstance(scan_data.get("scan"), dict) else {}
    scan_summary = scan_data.get("scanSummary") if isinstance(scan_data.get("scanSummary"), dict) else {}

    user_payload = {
        "task": {
            "id": task_id,
            "title": title,
            "raw_request": raw_request,
            "target_branch": target_branch,
        },
        "scan_summary": scan_summary,
        "scan_context": {
            "solution_paths": scan.get("solutionPaths") or [],
            "primary_projects": [
                {
                    "path": project.get("path"),
                    "name": project.get("name"),
                    "rootNamespace": project.get("rootNamespace"),
                    "outputType": project.get("outputType"),
                    "projectStyle": project.get("projectStyle"),
                }
                for project in (scan.get("projects") or [])[:12]
                if isinstance(project, dict) and not bool(project.get("isTestProject"))
            ],
            "test_projects": [
                project.get("path")
                for project in (scan.get("testProjects") or [])[:8]
                if isinstance(project, dict)
            ],
            "config_files": scan.get("configFiles") or [],
            "namespace_samples": scan.get("namespaceSamples") or [],
            "controller_files": scan.get("controllerFiles") or [],
            "service_files": scan.get("serviceFiles") or [],
            "repository_files": scan.get("repositoryFiles") or [],
            "dto_files": scan.get("dtoFiles") or [],
            "entity_files": scan.get("entityFiles") or [],
            "form_files": scan.get("formFiles") or [],
            "designer_files": scan.get("designerFiles") or [],
        },
        "artifact_contract": _build_artifact_contract(),
        "global_constraints": [
            "Use only information supported by the task request and repository scan.",
            "If information is uncertain, place it under Open Questions, Unknowns, or Reviewer Notes rather than presenting it as fact.",
            "For WinForms-style desktop projects, prefer manual validation guidance when no automated tests are discovered.",
            "Do not emit code-first implementation patches as the main body of the spec.",
            "Return JSON only using the contract { artifacts: [{ kind, content }] }.",
        ],
    }

    return [
        {
            "role": "system",
            "content": (
                "You are a senior specification planner for C# repositories. "
                "Generate exactly five markdown artifacts for a specification-driven planning workflow. "
                "Your output must be consistent, conservative, and grounded in the repository scan. "
                "Return valid JSON only with one top-level key named artifacts. "
                "Each artifact must contain kind and content. Do not omit any required artifact kind. "
                "Use the exact required section titles for each artifact. "
                "Do not invent unsupported files, classes, services, tests, or APIs. "
                "When uncertain, explicitly state the uncertainty in the appropriate section instead of guessing."
            ),
        },
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, indent=2)},
    ]


def _normalize_artifacts(payload: dict[str, object]) -> list[dict[str, str]]:
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list):
        raise RuntimeError("LLM response missing artifacts array")

    normalized: list[dict[str, str]] = []
    for kind, _filename in ARTIFACT_SPECS:
        match = next(
            (
                artifact
                for artifact in artifacts
                if isinstance(artifact, dict) and artifact.get("kind") == kind and isinstance(artifact.get("content"), str)
            ),
            None,
        )
        if match is None:
            raise RuntimeError(f"LLM response missing artifact content for kind={kind}")
        normalized.append({"kind": kind, "content": _normalize_markdown_artifact(kind, str(match["content"]))})

    return normalized


def generate_artifacts_via_llm(
    task: dict[str, object],
    scan_data: dict[str, object],
    *,
    api_key: str,
    model: str,
    base_url: str,
    temperature: float,
    max_tokens: int,
    timeout_seconds: float,
) -> tuple[list[dict[str, str]], dict[str, object]]:
    # 中文註解：第一版採用 OpenAI 相容的 chat completions API，避免為了切入 LLM 額外新增 SDK 依賴。
    if not api_key.strip():
        raise RuntimeError("SPEC_PILOT_LLM_API_KEY is required when SPEC_PILOT_SPEC_GENERATOR_MODE=llm")
    if not model.strip():
        raise RuntimeError("SPEC_PILOT_LLM_MODEL is required when SPEC_PILOT_SPEC_GENERATOR_MODE=llm")

    request_payload = {
        "model": model,
        "messages": _build_messages(task, scan_data),
        "response_format": {"type": "json_object"},
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    with httpx.Client(timeout=timeout_seconds) as client:
        response = client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=request_payload,
        )
        response.raise_for_status()
        response_payload = response.json()

    message_content = (
        (((response_payload.get("choices") or [{}])[0].get("message") or {}).get("content"))
        if isinstance(response_payload, dict)
        else None
    )
    if not isinstance(message_content, str) or not message_content.strip():
        raise RuntimeError("LLM response did not contain a JSON content payload")

    parsed = json.loads(_trim_json_content(message_content))
    artifacts = _normalize_artifacts(parsed)
    return artifacts, {
        "llm_generation_attempted": True,
        "generator_mode": "llm",
        "llm_model_used": model,
        "llm_status": "success",
        "llm_error_message": None,
        "llm_temperature": temperature,
        "llm_max_tokens": max_tokens,
    }