from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any


def _task_value(task: dict[str, object], key: str, fallback: str) -> str:
    value = task.get(key)
    if isinstance(value, str) and value.strip():
        return value
    return fallback


class VSCodeBridge:
    def __init__(
        self,
        repo_path: str,
        code_command: str = "code",
        extension_dev_path: str | None = None,
        bridge_namespace: str = "desktop-agent",
    ) -> None:
        self.repo_path = Path(repo_path)
        self.code_command = code_command
        self.extension_dev_path = Path(extension_dev_path) if extension_dev_path else None
        self.bridge_namespace = bridge_namespace.strip() or "desktop-agent"

    def _task_namespace(self, task_id: str) -> str:
        return f"{self.bridge_namespace}-{task_id}"

    def _bridge_directory(self, task_id: str) -> Path:
        return self.repo_path / ".specpilot" / self._task_namespace(task_id)

    def _request_path(self, task_id: str) -> Path:
        return self._bridge_directory(task_id) / "pending-task.json"

    def _result_path(self, task_id: str) -> Path:
        return self._bridge_directory(task_id) / f"result-{task_id}.json"

    def _write_request_file(self, task_id: str, title: str, raw_request: str, target_branch: str) -> None:
        bridge_directory = self._bridge_directory(task_id)
        bridge_directory.mkdir(parents=True, exist_ok=True)
        payload = {
            "taskId": task_id,
            "title": title,
            "request": raw_request,
            "targetBranch": target_branch,
        }
        self._request_path(task_id).write_text(json.dumps(payload, indent=2), encoding="utf8")

    def _launch_vscode(self, task_id: str) -> None:
        bridge_directory = self._bridge_directory(task_id)
        bridge_directory.mkdir(parents=True, exist_ok=True)

        command = [
            self.code_command,
            "--new-window",
            "--user-data-dir",
            str(bridge_directory / "vscode-user-data"),
        ]

        if self.extension_dev_path is not None:
            command.extend(["--extensionDevelopmentPath", str(self.extension_dev_path), "--disable-extensions"])

        command.append(str(self.repo_path))

        launch_environment = dict(__import__("os").environ)
        launch_environment["SPEC_PILOT_BRIDGE_NAMESPACE"] = self._task_namespace(task_id)

        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=launch_environment,
        )

    def _wait_for_result(self, task_id: str, timeout_seconds: float = 30.0) -> dict[str, object]:
        result_path = self._result_path(task_id)
        deadline = time.time() + timeout_seconds
        last_decode_error: str | None = None

        while time.time() < deadline:
            if result_path.exists():
                try:
                    return json.loads(result_path.read_text(encoding="utf8"))
                except json.JSONDecodeError as error:
                    last_decode_error = str(error)
            time.sleep(0.5)

        pending_exists = self._request_path(task_id).exists()
        raise TimeoutError(
            "Timed out waiting for VS Code result file: "
            f"{result_path} | pending request exists={pending_exists} | repo={self.repo_path}"
            f" | last decode error={last_decode_error}"
        )

    def run_spec_task(self, task: dict[str, object]) -> dict[str, Any]:
        task_id = _task_value(task, "id", "task-unknown")
        title = _task_value(task, "title", "Untitled change request")
        raw_request = _task_value(task, "raw_request", "No request supplied.")
        target_branch = _task_value(task, "target_branch", f"spec/{task_id}")

        self._write_request_file(task_id, title, raw_request, target_branch)

        result_path = self._result_path(task_id)
        if result_path.exists():
            result_path.unlink()

        self._launch_vscode(task_id)
        result = self._wait_for_result(task_id)

        result_task_id = result.get("taskId")
        if result_task_id != task_id:
            raise RuntimeError(
                f"VS Code returned mismatched task result. expected={task_id} actual={result_task_id}"
            )

        artifacts: list[dict[str, str]] = []
        for artifact in result.get("artifacts", []):
            if not isinstance(artifact, dict):
                continue

            kind = artifact.get("kind")
            file_path = artifact.get("filePath")
            if not isinstance(kind, str) or not isinstance(file_path, str):
                continue

            artifact_path = Path(file_path)
            if not artifact_path.exists():
                continue

            artifacts.append(
                {
                    "kind": kind,
                    "content": artifact_path.read_text(encoding="utf8"),
                }
            )

        return {
            "artifacts": artifacts,
            "diagnostics": {
                "generated_at": result.get("generatedAt"),
                "extension_version": result.get("extensionVersion"),
                "scan_summary": {
                    "solution_count": ((result.get("scanSummary") or {}).get("solutionCount") or 0),
                    "project_count": ((result.get("scanSummary") or {}).get("projectCount") or 0),
                    "test_project_count": ((result.get("scanSummary") or {}).get("testProjectCount") or 0),
                    "config_file_count": ((result.get("scanSummary") or {}).get("configFileCount") or 0),
                    "namespace_sample_count": ((result.get("scanSummary") or {}).get("namespaceSampleCount") or 0),
                    "legacy_desktop_project_count": ((result.get("scanSummary") or {}).get("legacyDesktopProjectCount") or 0),
                    "primary_project_paths": ((result.get("scanSummary") or {}).get("primaryProjectPaths") or []),
                    "legacy_desktop_project_paths": ((result.get("scanSummary") or {}).get("legacyDesktopProjectPaths") or []),
                    "solution_paths": ((result.get("scanSummary") or {}).get("solutionPaths") or []),
                    "config_files": ((result.get("scanSummary") or {}).get("configFiles") or []),
                    "config_kinds": ((result.get("scanSummary") or {}).get("configKinds") or []),
                    "project_types": ((result.get("scanSummary") or {}).get("projectTypes") or []),
                },
            },
        }
