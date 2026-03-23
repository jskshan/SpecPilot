from __future__ import annotations

import os
import time
from dataclasses import dataclass

import httpx

from event_reporter import EventReporter
from llm_spec_generator import build_template_artifacts, generate_artifacts_via_llm, write_artifacts_to_repo
from repo_guard import RepoGuard
from vscode_bridge import VSCodeBridge


@dataclass(slots=True)
class AgentConfig:
    api_base_url: str
    machine_name: str
    repo_path: str
    code_command: str
    vscode_window_mode: str = "normal"
    spec_generator_mode: str = "template"
    llm_provider: str = "openai"
    llm_model: str = ""
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 1000
    llm_timeout_seconds: float = 30.0
    llm_template_fallback: bool = True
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

    def _merge_diagnostics(
        self,
        base_diagnostics: dict[str, object] | None,
        updates: dict[str, object],
    ) -> dict[str, object]:
        merged = dict(base_diagnostics or {})
        merged.update(updates)
        return merged

    def _generate_artifacts(self, run_id: str, task: dict[str, object], generated_result: dict[str, object]) -> tuple[list[dict[str, str]], dict[str, object]]:
        base_diagnostics = generated_result.get("diagnostics") if isinstance(generated_result.get("diagnostics"), dict) else {}
        scan_data = generated_result.get("scan_data") if isinstance(generated_result.get("scan_data"), dict) else {}

        if self.config.spec_generator_mode != "llm":
            artifacts = generated_result.get("artifacts") if isinstance(generated_result.get("artifacts"), list) else []
            output_directory = write_artifacts_to_repo(self.config.repo_path, str(task["id"]), artifacts)
            return artifacts, self._merge_diagnostics(
                base_diagnostics,
                {
                    "generator_mode": "template",
                    "llm_generation_attempted": False,
                    "llm_model_used": None,
                    "llm_status": "disabled",
                    "llm_error_message": None,
                    "output_directory": output_directory,
                },
            )

        self.reporter.report(run_id, task["id"], "llm_generation", "info", "Generating spec artifacts via LLM")
        try:
            artifacts, llm_diagnostics = generate_artifacts_via_llm(
                task,
                scan_data,
                api_key=self.config.llm_api_key,
                model=self.config.llm_model,
                base_url=self.config.llm_base_url,
                temperature=self.config.llm_temperature,
                max_tokens=self.config.llm_max_tokens,
                timeout_seconds=self.config.llm_timeout_seconds,
            )
            output_directory = write_artifacts_to_repo(self.config.repo_path, str(task["id"]), artifacts)
            return artifacts, self._merge_diagnostics(base_diagnostics, {**llm_diagnostics, "output_directory": output_directory})
        except Exception as error:
            if not self.config.llm_template_fallback:
                raise
            self.reporter.report(
                run_id,
                task["id"],
                "llm_generation",
                "warning",
                f"LLM generation failed, falling back to template artifacts: {error}",
            )
            artifacts = build_template_artifacts(task, scan_data)
            output_directory = write_artifacts_to_repo(self.config.repo_path, str(task["id"]), artifacts)
            return artifacts, self._merge_diagnostics(
                base_diagnostics,
                {
                    "generator_mode": "llm",
                    "llm_generation_attempted": True,
                    "llm_model_used": self.config.llm_model or None,
                    "llm_status": "fallback",
                    "llm_error_message": str(error),
                    "output_directory": output_directory,
                },
            )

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
            artifacts, diagnostics = self._generate_artifacts(run_id, task, generated_result)
            updated_count = self.reporter.sync_artifacts(
                task["id"],
                artifacts,
                diagnostics,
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
