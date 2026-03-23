from pydantic import BaseModel, Field

from app.schemas.project import ProjectCreate


class AgentProfileRuntimeRead(BaseModel):
    machine_name: str = Field(min_length=1)
    repo_path: str = Field(min_length=1)
    bridge_namespace: str = Field(min_length=1)
    poll_interval_seconds: float = Field(default=5.0, gt=0)
    vscode_window_mode: str = Field(default="normal", min_length=1)


class AgentProfileRead(BaseModel):
    id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    description: str = ""
    seed_project_binding: bool = True
    default_for_frontend: bool = False
    default_for_agent: bool = False
    project: ProjectCreate
    runtime: AgentProfileRuntimeRead


class AgentProfileListRead(BaseModel):
    profiles: list[AgentProfileRead] = Field(default_factory=list)