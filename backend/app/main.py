from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import ai, health, map_data, od, overview, realtime, station, system, timeseries
from app.core.config import settings
from app.core.handlers import register_exception_handlers

app = FastAPI(title=settings.app_name, version=settings.app_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(overview.router)
app.include_router(timeseries.router)
app.include_router(map_data.router)
app.include_router(od.router)
app.include_router(station.router)
app.include_router(realtime.router)
app.include_router(system.router)
app.include_router(ai.router)
register_exception_handlers(app)


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }
