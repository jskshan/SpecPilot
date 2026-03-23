from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent import router as agent_router
from app.api.projects import router as projects_router
from app.api.tasks import router as tasks_router
from app.services.orchestrator import ensure_default_projects

app = FastAPI(title="SpecPilot Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects_router, prefix="/projects", tags=["projects"])
app.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
app.include_router(agent_router, prefix="/agent", tags=["agent"])


@app.on_event("startup")
def startup_seed_defaults() -> None:
    # 中文註解：目前產品由 agent profile registry 決定要預先建立哪些固定專案 binding。
    ensure_default_projects()


@app.get("/")
def read_root() -> dict[str, str]:
    return {"name": "SpecPilot Backend", "status": "ok"}
