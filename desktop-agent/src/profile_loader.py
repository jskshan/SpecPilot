from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AgentProfileRuntime:
    machine_name: str
    repo_path: str
    bridge_namespace: str
    poll_interval_seconds: float
    vscode_window_mode: str


@dataclass(slots=True)
class AgentProfileDefinition:
    id: str
    display_name: str
    default_for_agent: bool
    runtime: AgentProfileRuntime


def _profile_config_path(workspace_root: Path) -> Path:
    return workspace_root / "config" / "agent-profiles.json"


def _resolve_repo_path(workspace_root: Path, repo_path: str) -> str:
    path = Path(repo_path)
    if path.is_absolute():
        return str(path)
    return str((workspace_root / path).resolve())


def load_agent_profiles(workspace_root: Path) -> list[AgentProfileDefinition]:
    # 中文註解：desktop-agent 與 backend 共用同一份 profile registry，讓 repo path 與 machine name 等預設值由設定檔決定。
    with _profile_config_path(workspace_root).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    profiles: list[AgentProfileDefinition] = []
    for item in payload.get("profiles", []):
        runtime = item.get("runtime") or {}
        profiles.append(
            AgentProfileDefinition(
                id=item["id"],
                display_name=item["display_name"],
                default_for_agent=bool(item.get("default_for_agent", False)),
                runtime=AgentProfileRuntime(
                    machine_name=runtime["machine_name"],
                    repo_path=_resolve_repo_path(workspace_root, runtime["repo_path"]),
                    bridge_namespace=runtime["bridge_namespace"],
                    poll_interval_seconds=float(runtime.get("poll_interval_seconds", 5)),
                    vscode_window_mode=str(runtime.get("vscode_window_mode", "normal")),
                ),
            )
        )

    return profiles


def resolve_agent_profile(workspace_root: Path, profile_id: str | None) -> AgentProfileDefinition | None:
    profiles = load_agent_profiles(workspace_root)
    if profile_id:
        return next((profile for profile in profiles if profile.id == profile_id), None)

    return next((profile for profile in profiles if profile.default_for_agent), None)