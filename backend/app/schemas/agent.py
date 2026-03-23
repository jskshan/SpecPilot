from pydantic import BaseModel, Field

from app.schemas.task import TaskDiagnosticsRead, TaskRead


class AgentHeartbeat(BaseModel):
    machine_name: str = Field(min_length=1)
    repo_path: str = Field(min_length=1)
    profile_id: str | None = None


class AgentPollRequest(BaseModel):
    machine_name: str = Field(min_length=1)
    profile_id: str | None = None


class AgentPollResponse(BaseModel):
    task: TaskRead | None = None


class RunEventCreate(BaseModel):
    run_id: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    step: str = Field(min_length=1)
    level: str = Field(min_length=1)
    message: str = Field(min_length=1)


class RunEventRead(RunEventCreate):
    id: str


class ArtifactSyncItem(BaseModel):
    kind: str = Field(min_length=1)
    content: str = Field(min_length=1)


class ArtifactSyncRequest(BaseModel):
    task_id: str = Field(min_length=1)
    artifacts: list[ArtifactSyncItem] = Field(default_factory=list)
    diagnostics: TaskDiagnosticsRead | None = None


class ArtifactSyncResponse(BaseModel):
    task_id: str
    updated_count: int
