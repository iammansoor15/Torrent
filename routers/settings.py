from fastapi import APIRouter, Request
from models.requests import UpdateSettingsRequest, GlobalSpeedLimitRequest
from models.responses import SettingsResponse
from models.settings import BackendSettings

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings(request: Request):
    sm = request.app.state.session_manager
    s = sm.settings
    return SettingsResponse(
        download_dir=s.download_dir,
        listen_port=s.listen_port,
        max_connections=s.max_connections,
        max_connections_per_torrent=s.max_connections_per_torrent,
        max_uploads=s.max_uploads,
        download_rate_limit=s.download_rate_limit,
        upload_rate_limit=s.upload_rate_limit,
        dht_enabled=s.dht_enabled,
    )


@router.put("", response_model=SettingsResponse)
async def update_settings(body: UpdateSettingsRequest, request: Request):
    sm = request.app.state.session_manager
    current = sm.settings.model_dump()
    updates = body.model_dump(exclude_none=True)
    current.update(updates)
    new_settings = BackendSettings(**current)
    sm.update_settings(new_settings)
    s = new_settings
    return SettingsResponse(
        download_dir=s.download_dir,
        listen_port=s.listen_port,
        max_connections=s.max_connections,
        max_connections_per_torrent=s.max_connections_per_torrent,
        max_uploads=s.max_uploads,
        download_rate_limit=s.download_rate_limit,
        upload_rate_limit=s.upload_rate_limit,
        dht_enabled=s.dht_enabled,
    )


@router.put("/speed-limit")
async def set_global_speed_limit(body: GlobalSpeedLimitRequest, request: Request):
    sm = request.app.state.session_manager
    session = sm.session
    settings = session.get_settings()
    settings["download_rate_limit"] = body.download_limit
    settings["upload_rate_limit"] = body.upload_limit
    session.apply_settings(settings)

    # Persist to settings
    s = sm.settings
    s.download_rate_limit = body.download_limit
    s.upload_rate_limit = body.upload_limit
    s.save()
    return {"status": "ok"}
