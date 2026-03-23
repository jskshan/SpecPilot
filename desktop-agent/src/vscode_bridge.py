from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any


def _task_value(task: dict[str, object], key: str, fallback: str) -> str:
    value = task.get(key)
    if isinstance(value, str) and value.strip():
        return value
    return fallback


def _resolve_vscode_executable(command: str) -> str:
    resolved_command = shutil.which(command) or command
    command_path = Path(resolved_command)
    if command_path.name.lower() not in {"code.cmd", "code"}:
        return resolved_command

    gui_executable = command_path.resolve().parents[1] / "Code.exe"
    if gui_executable.exists():
        return str(gui_executable)

    return resolved_command


class VSCodeBridge:
    def __init__(
        self,
        repo_path: str,
        code_command: str = "code",
        extension_dev_path: str | None = None,
        bridge_namespace: str = "desktop-agent",
        vscode_window_mode: str = "normal",
    ) -> None:
        self.repo_path = Path(repo_path)
        self.code_command = code_command
        self.launch_command = _resolve_vscode_executable(code_command)
        self.extension_dev_path = Path(extension_dev_path) if extension_dev_path else None
        self.bridge_namespace = bridge_namespace.strip() or "desktop-agent"
        self.vscode_window_mode = (vscode_window_mode or "normal").strip().lower()
        self.debug_launch = __import__("os").environ.get("SPEC_PILOT_DEBUG_VSCODE_LAUNCH", "").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

    def _build_launch_options(self) -> dict[str, object]:
        launch_options: dict[str, object] = {
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }

        if os.name != "nt":
            return launch_options

        if self.vscode_window_mode not in {"minimized", "hidden"}:
            return launch_options

        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0 if self.vscode_window_mode == "hidden" else 7
        launch_options["startupinfo"] = startupinfo
        return launch_options

    def _hide_process_windows(self, process_id: int, timeout_seconds: float = 10.0) -> None:
        if os.name != "nt":
            return

        user32 = ctypes.windll.user32
        hidden_any_window = False
        deadline = time.time() + timeout_seconds

        while time.time() < deadline:
            window_handles: list[int] = []

            @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            def enum_windows_callback(hwnd: int, _lparam: int) -> bool:
                window_process_id = ctypes.c_ulong()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(window_process_id))
                if window_process_id.value != process_id:
                    return True
                if user32.IsWindowVisible(hwnd):
                    window_handles.append(hwnd)
                return True

            user32.EnumWindows(enum_windows_callback, 0)

            for hwnd in window_handles:
                user32.ShowWindow(hwnd, 0)
                hidden_any_window = True

            if hidden_any_window:
                return

            time.sleep(0.2)

    def _task_namespace(self, task_id: str) -> str:
        return f"{self.bridge_namespace}-{task_id}"

    def _bridge_directory(self, task_id: str) -> Path:
        return self.repo_path / ".specpilot" / self._task_namespace(task_id)

    def _request_path(self, task_id: str) -> Path:
        return self._bridge_directory(task_id) / "pending-task.json"

    def _result_path(self, task_id: str) -> Path:
        return self._bridge_directory(task_id) / f"result-{task_id}.json"

    def _user_data_dir(self, task_id: str) -> Path:
        return self._bridge_directory(task_id) / "vscode-user-data"

    def _prepare_user_data_dir(self, task_id: str) -> Path:
        user_data_dir = self._user_data_dir(task_id)
        settings_directory = user_data_dir / "User"
        settings_directory.mkdir(parents=True, exist_ok=True)

        settings_path = settings_directory / "settings.json"
        settings_payload = {
            # 中文註解：這個 user-data-dir 只給 agent 任務使用，直接停用 workspace trust 與 startup UI，避免自動化流程被互動視窗阻塞。
            "security.workspace.trust.enabled": False,
            "security.workspace.trust.startupPrompt": "never",
            "workbench.startupEditor": "none",
            "window.restoreWindows": "none",
            "update.mode": "none",
        }
        settings_path.write_text(json.dumps(settings_payload, indent=2), encoding="utf8")
        return user_data_dir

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
        user_data_dir = self._prepare_user_data_dir(task_id)

        command = [
            self.launch_command,
            "--new-window",
            "--disable-workspace-trust",
            "--skip-welcome",
            "--skip-release-notes",
            "--user-data-dir",
            str(user_data_dir),
        ]

        if self.extension_dev_path is not None:
            command.extend(["--extensionDevelopmentPath", str(self.extension_dev_path), "--disable-extensions"])

        command.append(str(self.repo_path))

        launch_environment = dict(os.environ)
        launch_environment["SPEC_PILOT_BRIDGE_NAMESPACE"] = self._task_namespace(task_id)

        if self.debug_launch:
            print("[SpecPilot][debug] task id:", task_id)
            print("[SpecPilot][debug] bridge directory:", bridge_directory)
            print("[SpecPilot][debug] request path:", self._request_path(task_id))
            print("[SpecPilot][debug] result path:", self._result_path(task_id))
            print("[SpecPilot][debug] vscode user data dir:", user_data_dir)
            print("[SpecPilot][debug] launch namespace:", launch_environment["SPEC_PILOT_BRIDGE_NAMESPACE"])
            print("[SpecPilot][debug] configured code command:", self.code_command)
            print("[SpecPilot][debug] resolved launch executable:", self.launch_command)
            print("[SpecPilot][debug] vscode window mode:", self.vscode_window_mode)
            print("[SpecPilot][debug] launch command:")
            print(" ".join(f'"{part}"' if " " in part else part for part in command))

        try:
            # 中文註解：目前 extension 必須依附 VS Code workbench 執行，這裡依 hidden/minimized/normal 模式控制自動化視窗的可見性。
            launch_options = self._build_launch_options()
            process = subprocess.Popen(
                command,
                env=launch_environment,
                **launch_options,
            )
            if self.vscode_window_mode == "hidden":
                # 中文註解：GUI app 啟動瞬間仍可能短暫顯示，這裡依 PID 枚舉視窗並再做一次強制隱藏，盡量把可見時間壓到最低。
                self._hide_process_windows(process.pid)
        except FileNotFoundError as error:
            raise RuntimeError(
                f"VS Code command not found: {self.launch_command}. Set SPEC_PILOT_CODE_COMMAND to Code.exe, code.cmd, or the full VS Code executable path."
            ) from error

    def _wait_for_result(self, task_id: str, timeout_seconds: float = 30.0) -> dict[str, object]:
        result_path = self._result_path(task_id)
        deadline = time.time() + timeout_seconds
        last_decode_error: str | None = None

        if self.debug_launch:
            print("[SpecPilot][debug] waiting for result file:", result_path)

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
            "scan_data": {
                "workspacePath": result.get("workspacePath"),
                "outputDirectory": result.get("outputDirectory"),
                "scan": result.get("scanData") or {},
                "scanSummary": result.get("scanSummary") or {},
            },
            "diagnostics": {
                "generated_at": result.get("generatedAt"),
                "extension_version": result.get("extensionVersion"),
                "generator_mode": result.get("generatorMode") or "template",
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
