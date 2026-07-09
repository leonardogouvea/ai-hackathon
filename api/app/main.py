from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.routers import health, stream, events, alerts, status


@asynccontextmanager
async def lifespan(app: FastAPI):
    # TODO: load detection model here on startup (issue #25)
    yield


app = FastAPI(
    title="Fall Detection API",
    description="Privacy-first elderly fall detection via WiFi CSI + Gemma reasoning",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["health"])
app.include_router(stream.router)
app.include_router(events.router)
app.include_router(alerts.router)
app.include_router(status.router)
