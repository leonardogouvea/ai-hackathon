from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import alerts, events, health, profiles, router_setup, sensor, status, stream
from app.services.detection import detection_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    detection_service.load()
    yield


app = FastAPI(
    title="WiFall Watch API",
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
app.include_router(profiles.router)
app.include_router(status.router)
app.include_router(router_setup.router)
app.include_router(sensor.router)
