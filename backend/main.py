from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from backend.api.routes import router
from backend.detection.detector import YoloDetector
from backend.services.monitor import State

app = FastAPI(title="Proximity AI", version="0.1.0")
app.state.monitor = State()
app.state.detector_factory = YoloDetector
app.include_router(router)
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True))
