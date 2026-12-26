import time
from collections import deque
from backend.alerts.engine import classify
from backend.distance.estimator import estimate
from backend.schemas.models import Settings

class State:
    def __init__(self):
        self.active = False
        self.settings = Settings()
        self.latest: list[dict] = []
        self.events: deque = deque(maxlen=50)
        self.clients = 0

class Analyzer:
    """Suaviza a distância de cada objeto rastreado e deduz o movimento."""
    def __init__(self, state: State):
        self.state, self.tracks = state, {}

    def process(self, detections, width, height, now=None):
        now = time.monotonic() if now is None else now
        s, out = self.state.settings, []
        self.tracks = {k: t for k, t in self.tracks.items() if now - t["seen"] < 2}
        for d in detections:
            x1, y1, x2, y2 = d["box"]
            raw = estimate(d["label"], y2 - y1, width, height, s.focal_ratio)
            motion, speed, dist = "unknown", 0.0, raw
            t = None
            if d["id"] is not None:
                t = self.tracks.setdefault(d["id"], {"hist": deque(maxlen=30), "level": None})
                t["seen"] = now
            if t is not None and raw is not None:
                hist = t["hist"]
                if hist:
                    dist = 0.35 * raw + 0.65 * hist[-1][1]
                hist.append((now, dist))
                recent = [p for p in hist if now - p[0] <= 1.5]
                if len(recent) >= 4 and recent[-1][0] - recent[0][0] >= 0.5:
                    mt = sum(p[0] for p in recent) / len(recent)
                    md = sum(p[1] for p in recent) / len(recent)
                    speed = sum((a - mt) * (b - md) for a, b in recent) / sum((a - mt) ** 2 for a, _ in recent)
                    motion = ("approaching" if speed < -s.speed_threshold else
                              "receding" if speed > s.speed_threshold else "still")
            level = classify(dist, motion, s)
            if t is not None and level != t["level"]:
                if level in ("yellow", "red"):
                    self.state.events.appendleft({"time": time.time(), "label": d["label"], "id": d["id"],
                                                  "level": level, "distance_m": round(dist, 2)})
                t["level"] = level
            # caixa cortada pela borda: altura incompleta, estimativa pouco confiável
            out.append({**d, "distance_m": None if dist is None else round(dist, 2), "motion": motion,
                        "speed_mps": round(speed, 2), "level": level,
                        "truncated": y1 <= 2 or y2 >= height - 2})
        self.state.latest = out
        return out
