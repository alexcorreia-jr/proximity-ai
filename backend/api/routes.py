import asyncio, logging, secrets
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, Header, HTTPException, Request, WebSocket, WebSocketDisconnect
from backend.core import config
from backend.detection.detector import decode
from backend.schemas.models import Settings
from backend.services.monitor import Analyzer

router, log = APIRouter(), logging.getLogger("api")

def admin(x_admin_token: str = Header("")):
    if config.ADMIN_TOKEN and not secrets.compare_digest(x_admin_token.encode(), config.ADMIN_TOKEN.encode()):
        raise HTTPException(401, "Token de administrador inválido")

def st(request: Request):
    return request.app.state.monitor

@router.get("/api/health")
def health():
    return {"status": "ok"}

@router.get("/api/cameras")
def cameras():
    return {"cameras": [], "note": "A enumeração é feita no navegador (MediaDevices.enumerateDevices)."}

@router.post("/api/monitoring/start", dependencies=[Depends(admin)])
def start(s=Depends(st)):
    s.active = True
    return {"active": True}

@router.post("/api/monitoring/stop", dependencies=[Depends(admin)])
def stop(s=Depends(st)):
    s.active, s.latest = False, []
    return {"active": False}

@router.get("/api/monitoring/status")
def status(s=Depends(st)):
    return {"active": s.active, "clients": s.clients}

@router.get("/api/detections", dependencies=[Depends(admin)])
def detections(s=Depends(st)):
    return {"detections": s.latest, "events": list(s.events)}

@router.get("/api/settings")
def get_settings(s=Depends(st)):
    return s.settings

@router.put("/api/settings", dependencies=[Depends(admin)])
def put_settings(new: Settings, s=Depends(st)):
    s.settings = new
    return new

@router.websocket("/ws/detect")
async def detect(ws: WebSocket):
    s = ws.app.state.monitor
    origin = ws.headers.get("origin")
    if origin and urlparse(origin).netloc != ws.headers.get("host"):
        return await ws.close(1008)
    await ws.accept()
    if s.clients >= config.MAX_CLIENTS:
        return await ws.close(1013)
    s.clients += 1
    try:
        if config.ADMIN_TOKEN:  # primeira mensagem = token (não vai para a URL nem logs)
            token = await asyncio.wait_for(ws.receive_text(), 5)
            if not secrets.compare_digest(token.encode(), config.ADMIN_TOKEN.encode()):
                return await ws.close(1008)
        detector = await asyncio.to_thread(ws.app.state.detector_factory)
        analyzer = Analyzer(s)
        while True:
            data = await ws.receive_bytes()
            if not s.active:
                await ws.send_json({"error": "Monitoramento parado"})
                continue
            if len(data) > config.MAX_FRAME_BYTES:
                await ws.close(1009)
                break
            try:
                img = decode(data)
                found = await asyncio.to_thread(detector.detect, img, s.settings.confidence)
                h, w = img.shape[:2]
                await ws.send_json({"detections": analyzer.process(found, w, h), "width": w,
                                    "height": h, "events": list(s.events)[:8]})
            except ValueError as e:
                await ws.send_json({"error": str(e)})
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("Falha no WebSocket")
        await ws.close(1011)
    finally:
        s.clients -= 1
