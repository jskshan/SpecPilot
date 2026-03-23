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
    print("[SpecPilot][debug] extension dev path:", config.extension_dev_path or "<none>")
    print("[SpecPilot][debug] bridge namespace:", config.bridge_namespace)


def main() -> None:
    workspace_root = _workspace_root()
    profile_id = os.getenv("SPEC_PILOT_AGENT_PROFILE", "").strip() or None
    selected_profile = resolve_agent_profile(workspace_root, profile_id)
    debug_launch = os.getenv("SPEC_PILOT_DEBUG_VSCODE_LAUNCH", "").strip().lower() in {"1", "true", "yes", "on"}
    poll_mode = os.getenv("SPEC_PILOT_AGENT_MODE", "once").strip().lower()
    default_poll_interval = (
        str(selected_profile.runtime.poll_interval_seconds)
        if selected_profile is not None
        else "5"
    )
    poll_interval_seconds = float(os.getenv("SPEC_PILOT_AGENT_POLL_INTERVAL", default_poll_interval))

    config = AgentConfig(
        api_base_url=os.getenv("SPEC_PILOT_API_BASE_URL", "http://127.0.0.1:8000"),
        machine_name=os.getenv(
            "SPEC_PILOT_MACHINE_NAME",
            selected_profile.runtime.machine_name if selected_profile is not None else "local-dev-machine",
        ),
        repo_path=os.getenv(
            "SPEC_PILOT_REPO_PATH",
            selected_profile.runtime.repo_path if selected_profile is not None else _default_test_project_path(),
        ),
        code_command=os.getenv("SPEC_PILOT_CODE_COMMAND", "code"),
        vscode_window_mode=os.getenv(
            "SPEC_PILOT_VSCODE_WINDOW_MODE",
            selected_profile.runtime.vscode_window_mode if selected_profile is not None else "normal",
        ),
        profile_id=selected_profile.id if selected_profile is not None else profile_id,
        extension_dev_path=os.getenv("SPEC_PILOT_EXTENSION_DEV_PATH", _default_extension_path()) or None,
        bridge_namespace=os.getenv(
            "SPEC_PILOT_BRIDGE_NAMESPACE",
            selected_profile.runtime.bridge_namespace if selected_profile is not None else "desktop-agent",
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
