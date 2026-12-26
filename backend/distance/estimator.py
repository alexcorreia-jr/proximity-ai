"""Modelo pinhole: distância = focal_px * altura_real / altura_na_imagem."""
HEIGHTS_M = {"person": 1.70, "bicycle": 1.05, "car": 1.50, "motorcycle": 1.10, "bus": 3.0,
             "truck": 3.0, "dog": 0.55, "cat": 0.30, "chair": 0.90, "bottle": 0.25,
             "cup": 0.10, "laptop": 0.23, "cell phone": 0.15, "backpack": 0.45, "tv": 0.55}

def estimate(label: str, box_h: float, frame_w: int, frame_h: int, focal_ratio: float):
    """Retorna metros aproximados, ou None se a classe não tem tamanho de referência."""
    real = HEIGHTS_M.get(label)
    if real is None or box_h <= 1:
        return None
    return focal_ratio * max(frame_w, frame_h) * real / box_h
