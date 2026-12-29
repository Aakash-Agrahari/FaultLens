from fastapi import FastAPI

from app.api.routes import (
    incidents,
    logs,
    investigation,
    approvals,
    auth,
)
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="FaultLens API",
    description="AI-powered Incident Intelligence Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(incidents.router)
app.include_router(logs.router)
app.include_router(investigation.router)
app.include_router(approvals.router)
app.include_router(auth.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to FaultLens!",
        "status": "Running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "FaultLens",
    }
