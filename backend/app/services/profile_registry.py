from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.schemas.profile import AgentProfileListRead, AgentProfileRead


def _workspace_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _profile_config_path() -> Path:
    return _workspace_root() / "config" / "agent-profiles.json"


@lru_cache(maxsize=1)
def load_agent_profiles() -> list[AgentProfileRead]:
    # 中文註解：固定專案與 agent 執行預設值統一由 profile registry 載入，避免 backend 與 desktop-agent 各自寫死。
    with _profile_config_path().open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    parsed = AgentProfileListRead.model_validate(payload)
    return parsed.profiles