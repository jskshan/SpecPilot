from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path


def _task_value(task: dict[str, object], key: str, fallback: str) -> str:
    value = task.get(key)
    if isinstance(value, str) and value.strip():
        return value
    return fallback


class VSCodeBridge:
    def __init__(self, repo_path: str, code_command: str = "code") -> None:
        self.repo_path = Path(repo_path)
        self.code_command = code_command

    def _bridge_directory(self) -> Path:
        return self.repo_path / ".specpilot"

    def _request_path(self) -> Path:
        return self._bridge_directory() / "pending-task.json"

    def _result_path(self, task_id: str) -> Path:
        return self._bridge_directory() / f"result-{task_id}.json"

    def _write_request_file(self, task_id: str, title: str, raw_request: str, target_branch: str) -> None:
        bridge_directory = self._bridge_directory()
        bridge_directory.mkdir(parents=True, exist_ok=True)
        payload = {
            "taskId": task_id,
            "title": title,
            "request": raw_request,
            "targetBranch": target_branch,
        }
        self._request_path().write_text(json.dumps(payload, indent=2), encoding="utf8")

    def _launch_vscode(self) -> None:
        subprocess.run(
            [self.code_command, "--reuse-window", str(self.repo_path)],
            check=True,
            capture_output=True,
            text=True,
        )

    def _wait_for_result(self, task_id: str, timeout_seconds: float = 30.0) -> dict[str, object]:
        result_path = self._result_path(task_id)
        deadline = time.time() + timeout_seconds

        while time.time() < deadline:
            if result_path.exists():
                return json.loads(result_path.read_text(encoding="utf8"))
            time.sleep(0.5)

        raise TimeoutError(f"Timed out waiting for VS Code result file: {result_path}")

    def run_spec_task(self, task: dict[str, object]) -> list[dict[str, str]]:
        task_id = _task_value(task, "id", "task-unknown")
        title = _task_value(task, "title", "Untitled change request")
        raw_request = _task_value(task, "raw_request", "No request supplied.")
        target_branch = _task_value(task, "target_branch", f"spec/{task_id}")

        self._write_request_file(task_id, title, raw_request, target_branch)

        result_path = self._result_path(task_id)
        if result_path.exists():
            result_path.unlink()

        self._launch_vscode()
        result = self._wait_for_result(task_id)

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

        if result_path.exists():
            result_path.unlink()

        return artifacts
