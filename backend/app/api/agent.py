from fastapi import APIRouter, HTTPException

from app.schemas.agent import (
    ArtifactSyncRequest,
    ArtifactSyncResponse,
    AgentHeartbeat,
    AgentPollRequest,
    AgentPollResponse,
    RunEventCreate,
    RunEventRead,
)
from app.schemas.profile import AgentProfileRead
from app.services.orchestrator import (
    get_task,
    ingest_run_event,
    list_agent_profiles,
    poll_next_task,
    register_heartbeat,
    sync_artifact_contents,
)

router = APIRouter()


@router.post("/heartbeat")
def post_heartbeat(payload: AgentHeartbeat) -> dict[str, str]:
    register_heartbeat(payload)
    return {"status": "recorded"}


@router.get("/profiles", response_model=list[AgentProfileRead])
def get_profiles() -> list[AgentProfileRead]:
    return list_agent_profiles()


@router.post("/poll", response_model=AgentPollResponse)
def post_poll(payload: AgentPollRequest) -> AgentPollResponse:
    task = poll_next_task(payload.profile_id)
    return AgentPollResponse(task=task)


@router.post("/runs/{run_id}/events", response_model=RunEventRead)
def post_run_event(run_id: str, payload: RunEventCreate) -> RunEventRead:
    if payload.run_id != run_id:
        raise HTTPException(status_code=400, detail="run_id mismatch")
    return ingest_run_event(payload)


@router.post("/tasks/{task_id}/artifacts", response_model=ArtifactSyncResponse)
def post_task_artifacts(task_id: str, payload: ArtifactSyncRequest) -> ArtifactSyncResponse:
    if payload.task_id != task_id:
        raise HTTPException(status_code=400, detail="task_id mismatch")

    task = get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    updated_count = sync_artifact_contents(task_id, payload.artifacts, payload.diagnostics)
    return ArtifactSyncResponse(task_id=task_id, updated_count=updated_count)
