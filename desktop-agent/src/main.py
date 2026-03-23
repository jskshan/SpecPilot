import os

from agent_service import AgentConfig, AgentService


def main() -> None:
    config = AgentConfig(
        api_base_url=os.getenv("SPEC_PILOT_API_BASE_URL", "http://127.0.0.1:8000"),
        machine_name=os.getenv("SPEC_PILOT_MACHINE_NAME", "local-dev-machine"),
        repo_path=os.getenv("SPEC_PILOT_REPO_PATH", r"D:\repos\sample-csharp-service"),
        code_command=os.getenv("SPEC_PILOT_CODE_COMMAND", "code"),
        extension_dev_path=os.getenv("SPEC_PILOT_EXTENSION_DEV_PATH") or None,
        bridge_namespace=os.getenv("SPEC_PILOT_BRIDGE_NAMESPACE", "desktop-agent"),
    )
    service = AgentService(config)
    service.run_once()


if __name__ == "__main__":
    main()
