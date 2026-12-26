from backend.schemas.models import Settings

def classify(distance, motion: str, s: Settings) -> str:
    if distance is None:
        return "unknown"
    if distance <= s.red_m:
        return "red"
    if distance <= s.yellow_m or motion == "approaching":
        return "yellow"
    return "green"
