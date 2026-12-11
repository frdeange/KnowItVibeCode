from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


class Health(BaseModel):
    status: str


def create_app(frontend: Path | None = None) -> FastAPI:
    app = FastAPI(title="KnowItVibeCode Starter")

    @app.get("/api/health")
    def health() -> Health:
        return Health(status="ok")

    assets = frontend
    if assets is None:
        assets = Path(__file__).resolve().parents[1] / "frontend" / "dist"
    if assets.is_dir():
        app.mount("/", StaticFiles(directory=assets, html=True), name="frontend")

    return app


app = create_app()
