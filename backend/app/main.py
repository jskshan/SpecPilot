from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent import router as agent_router
from app.api.projects import router as projects_router
from app.api.tasks import router as tasks_router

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


@app.get("/")
def read_root() -> dict[str, str]:
    return {"name": "SpecPilot Backend", "status": "ok"}
