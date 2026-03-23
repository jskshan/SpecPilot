from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)
    description: str = ""
    gitlab_project_id: str = ""
    repository_url: str = ""
    default_branch: str = "main"
    agent_profile_id: str | None = None


class ProjectRead(ProjectCreate):
    id: str
