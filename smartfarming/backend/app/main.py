from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import image, sensor, label
from .database import close_db, init_db


def create_app() -> FastAPI:
    """
    Application factory for the SmartFarming backend.

    This keeps the app configuration in one place so it is easy
    to reuse for local development, deployment, and testing.
    """
    app = FastAPI(
        title="SmartFarming AI Backend",
        description="Multi-plant, multi-disease detection API for leaf images and sensor data.",
        version="0.1.0",
    )

    # Allow the React frontend and local tools to call the API during development.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routers
    app.include_router(image.router, prefix="/image", tags=["image"])
    app.include_router(sensor.router, prefix="/sensor", tags=["sensor"])
    app.include_router(label.router, prefix="/label", tags=["label"])

    @app.on_event("startup")
    async def _on_startup() -> None:  # pragma: no cover - simple wiring
        await init_db()

    @app.on_event("shutdown")
    async def _on_shutdown() -> None:  # pragma: no cover - simple wiring
        await close_db()

    return app


app = create_app()

