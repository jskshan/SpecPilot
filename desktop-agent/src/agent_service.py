from __future__ import annotations

import os
import time
from dataclasses import dataclass

import httpx

from event_reporter import EventReporter
from repo_guard import RepoGuard
from vscode_bridge import VSCodeBridge


@dataclass(slots=True)
class AgentConfig:
    api_base_url: str
    machine_name: str
    repo_path: str
    code_command: str
    vscode_window_mode: str = "normal"
    profile_id: str | None = None
    extension_dev_path: str | None = None
    bridge_namespace: str = "desktop-agent"


class AgentService:
    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.client = httpx.Client(base_url=config.api_base_url, timeout=10.0)
        self.repo_guard = RepoGuard(config.repo_path)
        self.bridge = VSCodeBridge(
            config.repo_path,
            config.code_command,
            config.extension_dev_path,
            config.bridge_namespace,
            config.vscode_window_mode,
        )
        self.reporter = EventReporter(self.client)

    def run_once(self) -> None:
        self.report_heartbeat()
        poll_response = self.client.post(
            "/agent/poll",
            json={
                "machine_name": self.config.machine_name,
                "profile_id": self.config.profile_id,
            },
        )
        poll_response.raise_for_status()
        task = poll_response.json().get("task")
        if task is None:
            debug_launch = os.getenv("SPEC_PILOT_DEBUG_VSCODE_LAUNCH", "").strip().lower() in {"1", "true", "yes", "on"}
            if debug_launch:
                print("[SpecPilot][debug] no queued task is available for this agent profile")
            return

        run_id = f"run-{task['id']}"
        try:
            self.repo_guard.assert_allowed()
            self.reporter.report(run_id, task["id"], "validate_workspace", "info", "Workspace validated")
            self.reporter.report(run_id, task["id"], "collect_context", "info", "Collecting C# solution context")
            generated_result = self.bridge.run_spec_task(task)
            updated_count = self.reporter.sync_artifacts(
                task["id"],
                generated_result["artifacts"],
                generated_result.get("diagnostics"),
            )
            self.reporter.report(
                run_id,
                task["id"],
                "write_artifacts",
                "info",
                f"Spec artifacts synchronized to backend content store: {updated_count}",
            )
            self.reporter.report(run_id, task["id"], "publish_result", "info", "Task ready for review")
        except Exception as error:
            self.reporter.report(run_id, task["id"], "run_failed", "error", str(error))
            self.reporter.mark_failed(task["id"])
            raise

    def run_forever(self, poll_interval_seconds: float) -> None:
        # 中文註解：常駐模式會固定輪詢 backend，讓使用者建立 task 後不需要再手動執行 bat。
        while True:
            try:
                self.run_once()
            except httpx.HTTPError:
                # 中文註解：backend 尚未啟動或暫時不可用時先等待，下次輪詢再重試。
                pass
            except Exception:
                # 中文註解：保留 agent 常駐能力，避免單次 task 失敗讓整個輪詢流程中止。
                pass

            time.sleep(poll_interval_seconds)

    def report_heartbeat(self) -> None:
        payload = {
            "machine_name": self.config.machine_name,
            "repo_path": self.config.repo_path,
            "profile_id": self.config.profile_id,
        }
        response = self.client.post("/agent/heartbeat", json=payload)
        response.raise_for_status()
