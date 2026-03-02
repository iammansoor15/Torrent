from fastapi import APIRouter, Request, UploadFile, File, Form, HTTPException
from models.requests import (
    AddMagnetRequest,
    SetFilePrioritiesRequest,
    SetSpeedLimitRequest,
    SetSequentialRequest,
    QueueActionRequest,
)
from models.responses import (
    TorrentListResponse,
    TorrentStatusResponse,
    TorrentDetailResponse,
    PeerInfoResponse,
    TrackerInfoResponse,
    FileInfoResponse,
)

router = APIRouter(prefix="/api/torrents", tags=["torrents"])


def _get_service(request: Request):
    return request.app.state.torrent_service


@router.get("", response_model=TorrentListResponse)
async def list_torrents(request: Request):
    service = _get_service(request)
    torrents = service.get_all_statuses()
    return TorrentListResponse(torrents=torrents)


@router.get("/{info_hash}", response_model=TorrentStatusResponse)
async def get_torrent(info_hash: str, request: Request):
    service = _get_service(request)
    status = service.get_status(info_hash)
    if not status:
        raise HTTPException(status_code=404, detail="Torrent not found")
    return status


@router.get("/{info_hash}/detail", response_model=TorrentDetailResponse)
async def get_torrent_detail(info_hash: str, request: Request):
    service = _get_service(request)
    detail = service.get_detail(info_hash)
    if not detail:
        raise HTTPException(status_code=404, detail="Torrent not found")
    return detail


@router.get("/{info_hash}/peers", response_model=list[PeerInfoResponse])
async def get_peers(info_hash: str, request: Request):
    service = _get_service(request)
    return service.get_peers(info_hash)


@router.get("/{info_hash}/trackers", response_model=list[TrackerInfoResponse])
async def get_trackers(info_hash: str, request: Request):
    service = _get_service(request)
    return service.get_trackers(info_hash)


@router.get("/{info_hash}/files", response_model=list[FileInfoResponse])
async def get_files(info_hash: str, request: Request):
    service = _get_service(request)
    return service.get_files(info_hash)


@router.get("/{info_hash}/pieces")
async def get_pieces(info_hash: str, request: Request):
    service = _get_service(request)
    return service.get_pieces(info_hash)


@router.post("/add/magnet")
async def add_magnet(body: AddMagnetRequest, request: Request):
    service = _get_service(request)
    info_hash = service.add_from_magnet(
        body.magnet_uri, body.save_path, body.sequential
    )
    return {"info_hash": info_hash}


@router.post("/add/file")
async def add_file(
    request: Request,
    file: UploadFile = File(...),
    save_path: str = Form(default=None),
    sequential: bool = Form(default=False),
):
    service = _get_service(request)
    file_bytes = await file.read()
    info_hash = service.add_from_file(
        file_bytes, save_path if save_path else None, sequential
    )
    return {"info_hash": info_hash}


@router.post("/{info_hash}/pause")
async def pause_torrent(info_hash: str, request: Request):
    service = _get_service(request)
    service.pause(info_hash)
    return {"status": "ok"}


@router.post("/{info_hash}/resume")
async def resume_torrent(info_hash: str, request: Request):
    service = _get_service(request)
    service.resume(info_hash)
    return {"status": "ok"}


@router.delete("/{info_hash}")
async def remove_torrent(
    info_hash: str, request: Request, delete_files: bool = False
):
    service = _get_service(request)
    service.remove(info_hash, delete_files)
    return {"status": "ok"}


@router.put("/{info_hash}/files/priorities")
async def set_file_priorities(
    info_hash: str, body: SetFilePrioritiesRequest, request: Request
):
    service = _get_service(request)
    service.set_file_priorities(info_hash, body.priorities)
    return {"status": "ok"}


@router.put("/{info_hash}/speed-limit")
async def set_speed_limit(
    info_hash: str, body: SetSpeedLimitRequest, request: Request
):
    service = _get_service(request)
    service.set_speed_limit(info_hash, body.download_limit, body.upload_limit)
    return {"status": "ok"}


@router.put("/{info_hash}/sequential")
async def set_sequential(
    info_hash: str, body: SetSequentialRequest, request: Request
):
    service = _get_service(request)
    service.set_sequential(info_hash, body.enabled)
    return {"status": "ok"}


@router.post("/{info_hash}/queue")
async def set_queue_position(
    info_hash: str, body: QueueActionRequest, request: Request
):
    service = _get_service(request)
    service.set_queue_position(info_hash, body.action)
    return {"status": "ok"}
