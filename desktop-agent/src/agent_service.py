from __future__ import annotations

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
        )
        self.reporter = EventReporter(self.client)

    def run_once(self) -> None:
        self.report_heartbeat()
        poll_response = self.client.post("/agent/poll")
        poll_response.raise_for_status()
        task = poll_response.json().get("task")
        if task is None:
            return

        run_id = f"run-{task['id']}"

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

    def report_heartbeat(self) -> None:
        payload = {
            "machine_name": self.config.machine_name,
            "repo_path": self.config.repo_path,
        }
        response = self.client.post("/agent/heartbeat", json=payload)
        response.raise_for_status()
