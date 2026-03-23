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


class TaskScanSummaryRead(BaseModel):
    solution_count: int = 0
    project_count: int = 0
    test_project_count: int = 0
    config_file_count: int = 0
    namespace_sample_count: int = 0
    legacy_desktop_project_count: int = 0
    primary_project_paths: list[str] = Field(default_factory=list)
    legacy_desktop_project_paths: list[str] = Field(default_factory=list)
    solution_paths: list[str] = Field(default_factory=list)
    config_files: list[str] = Field(default_factory=list)
    config_kinds: list[str] = Field(default_factory=list)
    project_types: list[str] = Field(default_factory=list)


class TaskDiagnosticsRead(BaseModel):
    generated_at: str | None = None
    extension_version: str | None = None
    generator_mode: str | None = None
    llm_generation_attempted: bool = False
    llm_model_used: str | None = None
    llm_temperature: float | None = None
    llm_max_tokens: int | None = None
    llm_status: str | None = None
    llm_error_message: str | None = None
    output_directory: str | None = None
    scan_summary: TaskScanSummaryRead | None = None


class TaskRead(BaseModel):
    id: str
    project_id: str
    agent_profile_id: str | None = None
    title: str
    raw_request: str
    normalized_request: str
    target_branch: str
    state: TaskState
    artifact_count: int = 0
    diagnostics: TaskDiagnosticsRead | None = None


class ArtifactRead(BaseModel):
    id: str
    task_id: str
    kind: str
    repo_relative_path: str


class ArtifactContentRead(ArtifactRead):
    content: str
