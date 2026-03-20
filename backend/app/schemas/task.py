from typing import Literal

from pydantic import BaseModel, Field

TaskState = Literal[
    "Draft",
    "Queued",
    "Dispatching",
    "RunningPlan",
    "WritingArtifacts",
    "ReviewPending",
    "ApprovedForImplementation",
    "Failed",
]


class TaskCreate(BaseModel):
    project_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    raw_request: str = Field(min_length=1)
    target_branch: str | None = None


class TaskRead(BaseModel):
    id: str
    project_id: str
    title: str
    raw_request: str
    normalized_request: str
    target_branch: str
    state: TaskState
    artifact_count: int = 0


class ArtifactRead(BaseModel):
    id: str
    task_id: str
    kind: str
    repo_relative_path: str


class ArtifactContentRead(ArtifactRead):
    content: str
