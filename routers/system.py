import time
import os
import signal
from fastapi import APIRouter, Request
from models.responses import HealthResponse

router = APIRouter(prefix="/api/system", tags=["system"])
_start_time = time.time()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        version="1.0.0",
        uptime_seconds=round(time.time() - _start_time, 1),
    )


@router.post("/shutdown")
async def shutdown(request: Request):
    session_manager = request.app.state.session_manager
    session_manager.stop()
    # Schedule process exit after response is sent
    os.kill(os.getpid(), signal.SIGTERM)
    return {"status": "shutting_down"}
