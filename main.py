import sys
import socket
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from config import API_HOST, API_PORT
from session_manager import SessionManager
from torrent_service import TorrentService
from routers import torrents, settings, system

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    sm = SessionManager()
    sm.start()
    app.state.session_manager = sm
    app.state.torrent_service = TorrentService(sm)
    logger.info(f"Backend started on {API_HOST}:{API_PORT}")
    yield
    # Shutdown
    sm.stop()
    logger.info("Backend shutdown complete")


app = FastAPI(title="TorrentDownloader Backend", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(torrents.router)
app.include_router(settings.router)
app.include_router(system.router)

def kill_port(port):
    """Kill any process using the given port."""
    import subprocess
    try:
        result = subprocess.run(
            ["netstat", "-ano"], capture_output=True, text=True
        )
        for line in result.stdout.splitlines():
            if f":{port}" in line and "LISTENING" in line:
                pid = line.strip().split()[-1]
                subprocess.run(["taskkill", "/F", "/PID", pid],
                               capture_output=True)
                logger.info(f"Killed process {pid} on port {port}")
    except Exception:
        pass


if __name__ == "__main__":
    kill_port(API_PORT)
    uvicorn.run(
        "main:app",
        host=API_HOST,
        port=API_PORT,
        log_level="info",
    )
