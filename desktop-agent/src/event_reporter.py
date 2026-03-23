from __future__ import annotations

from typing import Sequence

import httpx


class EventReporter:
    def __init__(self, client: httpx.Client) -> None:
        self.client = client

    def report(self, run_id: str, task_id: str, step: str, level: str, message: str) -> None:
        payload = {
            "run_id": run_id,
            "task_id": task_id,
            "step": step,
            "level": level,
            "message": message,
        }
        response = self.client.post(f"/agent/runs/{run_id}/events", json=payload)
        response.raise_for_status()

    def sync_artifacts(
        self,
        task_id: str,
        artifacts: Sequence[dict[str, str]],
        diagnostics: dict[str, object] | None = None,
    ) -> int:
        payload = {
            "task_id": task_id,
            "artifacts": list(artifacts),
            "diagnostics": diagnostics,
        }
        response = self.client.post(f"/agent/tasks/{task_id}/artifacts", json=payload)
        response.raise_for_status()
        data = response.json()
        return int(data.get("updated_count", 0))

    def mark_failed(self, task_id: str) -> None:
        response = self.client.post(f"/tasks/{task_id}/reject")
        response.raise_for_status()
