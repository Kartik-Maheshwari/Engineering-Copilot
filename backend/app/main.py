from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent import router as agent_router
from app.api.chat import router as chat_router
from app.api.github import router as github_router
from app.api.repositories import router as repositories_router
from app.api.tools import router as tools_router


app = FastAPI(
    title="AI Engineering Copilot",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(github_router)
app.include_router(repositories_router)
app.include_router(tools_router)
app.include_router(agent_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}