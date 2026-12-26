import cv2
import numpy as np
from backend.core import config

def decode(data: bytes):
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Frame inválido")
    if max(img.shape[:2]) > 1920:
        raise ValueError("Resolução acima do limite")
    return img

class YoloDetector:
    """Uma instância por conexão, pois o rastreador guarda estado."""
    def __init__(self):
        from ultralytics import YOLO
        self.model = YOLO(config.MODEL_PATH)

    def detect(self, image, confidence: float):
        r = self.model.track(image, persist=True, conf=confidence, verbose=False)[0]
        return [{"id": None if b.id is None else int(b.id), "label": r.names[int(b.cls)],
                 "confidence": round(float(b.conf), 2), "box": [round(v, 1) for v in b.xyxy[0].tolist()]}
                for b in r.boxes]
