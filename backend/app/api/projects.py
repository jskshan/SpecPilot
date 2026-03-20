from fastapi import APIRouter

from app.schemas.project import ProjectCreate, ProjectRead
from app.services.orchestrator import create_project, list_projects

router = APIRouter()


@router.post("", response_model=ProjectRead)
def post_project(payload: ProjectCreate) -> ProjectRead:
    return create_project(payload)


@router.get("", response_model=list[ProjectRead])
def get_projects() -> list[ProjectRead]:
    return list_projects()
