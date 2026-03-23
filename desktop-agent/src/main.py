import json
import os
from pathlib import Path

from agent_service import AgentConfig, AgentService
from profile_loader import resolve_agent_profile


def _workspace_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _default_test_project_path() -> str:
    return str(_workspace_root().parent / "Test_Project")


def _default_extension_path() -> str:
    return str(_workspace_root() / "vscode-extension")


def _load_local_runtime_overrides(workspace_root: Path) -> dict[str, str]:
    # 中文註解：本機覆寫檔只作為未設定環境變數時的後備來源，避免把機敏設定硬寫進版本控制檔案。
    override_path = workspace_root / "config" / "local-runtime-overrides.json"
    if not override_path.exists():
        return {}

    try:
        raw_content = json.loads(override_path.read_text(encoding="utf8"))
    except (OSError, json.JSONDecodeError):
        return {}

    if not isinstance(raw_content, dict):
        return {}

    overrides: dict[str, str] = {}
    for key, value in raw_content.items():
        if not isinstance(key, str) or not key.startswith("SPEC_PILOT_"):
            continue
        if value is None:
            continue
        overrides[key] = str(value).strip()

    return overrides


def _read_setting(name: str, default: str, overrides: dict[str, str]) -> str:
    env_value = os.getenv(name)
    if env_value is not None and env_value.strip() != "":
        return env_value.strip()

    override_value = overrides.get(name, "").strip()
    if override_value != "":
        return override_value

    return default


def _print_debug_configuration(
    profile_id: str | None,
    poll_mode: str,
    poll_interval_seconds: float,
    config: AgentConfig,
) -> None:
    # 中文註解：debug 模式下先把 agent 解析後的實際執行設定印出，方便定位 profile、repo path 與 VS Code CLI 是否正確。
    print("[SpecPilot][debug] profile:", profile_id or "<none>")
    print("[SpecPilot][debug] agent mode:", poll_mode)
    print("[SpecPilot][debug] poll interval:", poll_interval_seconds)
    print("[SpecPilot][debug] api base url:", config.api_base_url)
    print("[SpecPilot][debug] machine name:", config.machine_name)
    print("[SpecPilot][debug] repo path:", config.repo_path)
    print("[SpecPilot][debug] code command:", config.code_command)
    print("[SpecPilot][debug] vscode window mode:", config.vscode_window_mode)
    print("[SpecPilot][debug] spec generator mode:", config.spec_generator_mode)
    print("[SpecPilot][debug] llm provider:", config.llm_provider)
    print("[SpecPilot][debug] llm model:", config.llm_model or "<none>")
    print("[SpecPilot][debug] llm base url:", config.llm_base_url)
    print("[SpecPilot][debug] llm temperature:", config.llm_temperature)
    print("[SpecPilot][debug] llm max tokens:", config.llm_max_tokens)
    print("[SpecPilot][debug] extension dev path:", config.extension_dev_path or "<none>")
    print("[SpecPilot][debug] bridge namespace:", config.bridge_namespace)


def main() -> None:
    workspace_root = _workspace_root()
    local_overrides = _load_local_runtime_overrides(workspace_root)
    profile_id = _read_setting("SPEC_PILOT_AGENT_PROFILE", "", local_overrides) or None
    selected_profile = resolve_agent_profile(workspace_root, profile_id)
    debug_launch = _read_setting("SPEC_PILOT_DEBUG_VSCODE_LAUNCH", "", local_overrides).lower() in {"1", "true", "yes", "on"}
    poll_mode = _read_setting("SPEC_PILOT_AGENT_MODE", "once", local_overrides).lower()
    default_poll_interval = (
        str(selected_profile.runtime.poll_interval_seconds)
        if selected_profile is not None
        else "5"
    )
    poll_interval_seconds = float(_read_setting("SPEC_PILOT_AGENT_POLL_INTERVAL", default_poll_interval, local_overrides))

    config = AgentConfig(
        api_base_url=_read_setting("SPEC_PILOT_API_BASE_URL", "http://127.0.0.1:8000", local_overrides),
        machine_name=_read_setting(
            "SPEC_PILOT_MACHINE_NAME",
            selected_profile.runtime.machine_name if selected_profile is not None else "local-dev-machine",
            local_overrides,
        ),
        repo_path=_read_setting(
            "SPEC_PILOT_REPO_PATH",
            selected_profile.runtime.repo_path if selected_profile is not None else _default_test_project_path(),
            local_overrides,
        ),
        code_command=_read_setting("SPEC_PILOT_CODE_COMMAND", "code", local_overrides),
        vscode_window_mode=_read_setting(
            "SPEC_PILOT_VSCODE_WINDOW_MODE",
            selected_profile.runtime.vscode_window_mode if selected_profile is not None else "normal",
            local_overrides,
        ),
        spec_generator_mode=_read_setting("SPEC_PILOT_SPEC_GENERATOR_MODE", "template", local_overrides).lower() or "template",
        llm_provider=_read_setting("SPEC_PILOT_LLM_PROVIDER", "openai", local_overrides).lower() or "openai",
        llm_model=_read_setting("SPEC_PILOT_LLM_MODEL", "", local_overrides),
        llm_api_key=_read_setting("SPEC_PILOT_LLM_API_KEY", "", local_overrides),
        llm_base_url=_read_setting("SPEC_PILOT_LLM_BASE_URL", "https://api.openai.com/v1", local_overrides),
        llm_temperature=float(_read_setting("SPEC_PILOT_LLM_TEMPERATURE", "0.7", local_overrides)),
        llm_max_tokens=int(_read_setting("SPEC_PILOT_LLM_MAX_TOKENS", "1000", local_overrides)),
        llm_timeout_seconds=float(_read_setting("SPEC_PILOT_LLM_TIMEOUT_SECONDS", "30", local_overrides)),
        llm_template_fallback=_read_setting("SPEC_PILOT_LLM_TEMPLATE_FALLBACK", "1", local_overrides).lower() not in {"0", "false", "no", "off"},
        profile_id=selected_profile.id if selected_profile is not None else profile_id,
        extension_dev_path=_read_setting("SPEC_PILOT_EXTENSION_DEV_PATH", _default_extension_path(), local_overrides) or None,
        bridge_namespace=_read_setting(
            "SPEC_PILOT_BRIDGE_NAMESPACE",
            selected_profile.runtime.bridge_namespace if selected_profile is not None else "desktop-agent",
            local_overrides,
        ),
    )

    if debug_launch:
        _print_debug_configuration(profile_id, poll_mode, poll_interval_seconds, config)

    service = AgentService(config)
    if poll_mode == "watch":
        service.run_forever(poll_interval_seconds)
        return

    service.run_once()


if __name__ == "__main__":
    main()
