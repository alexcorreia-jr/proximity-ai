import logging, os
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
MODEL_PATH = os.getenv("MODEL_PATH", "backend/models/yolov8n.pt")
MAX_FRAME_BYTES = int(os.getenv("MAX_FRAME_BYTES", 1_000_000))
MAX_CLIENTS = int(os.getenv("MAX_CLIENTS", 2))
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
