from fastapi import APIRouter, HTTPException

from app.schemas.task import ArtifactContentRead, ArtifactRead, TaskCreate, TaskRead
from app.services.orchestrator import (
    approve_task,
    create_task,
    get_artifact_content,
    get_artifacts,
    get_task,
    list_tasks,
    reject_task,
)

router = APIRouter()


@router.post("", response_model=TaskRead)
def post_task(payload: TaskCreate) -> TaskRead:
    return create_task(payload)


@router.get("", response_model=list[TaskRead])
def get_tasks() -> list[TaskRead]:
    return list_tasks()


@router.get("/{task_id}", response_model=TaskRead)
def get_task_detail(task_id: str) -> TaskRead:
    task = get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/approve", response_model=TaskRead)
def post_approve_task(task_id: str) -> TaskRead:
    task = approve_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/reject", response_model=TaskRead)
def post_reject_task(task_id: str) -> TaskRead:
    task = reject_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/{task_id}/artifacts", response_model=list[ArtifactRead])
def get_task_artifacts(task_id: str) -> list[ArtifactRead]:
    return get_artifacts(task_id)


@router.get("/{task_id}/artifacts/{artifact_id}", response_model=ArtifactContentRead)
def get_task_artifact_content(task_id: str, artifact_id: str) -> ArtifactContentRead:
    artifact = get_artifact_content(task_id, artifact_id)
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return artifact
