from pydantic import BaseModel


class AddMagnetRequest(BaseModel):
    magnet_uri: str
    save_path: str | None = None
    sequential: bool = False


class SetFilePrioritiesRequest(BaseModel):
    priorities: list[int]


class SetSpeedLimitRequest(BaseModel):
    download_limit: int = 0
    upload_limit: int = 0


class SetSequentialRequest(BaseModel):
    enabled: bool


class QueueActionRequest(BaseModel):
    action: str  # "up", "down", "top", "bottom"


class GlobalSpeedLimitRequest(BaseModel):
    download_limit: int = 0
    upload_limit: int = 0


class UpdateSettingsRequest(BaseModel):
    download_dir: str | None = None
    listen_port: int | None = None
    max_connections: int | None = None
    max_connections_per_torrent: int | None = None
    max_uploads: int | None = None
    dht_enabled: bool | None = None
    lsd_enabled: bool | None = None
    pex_enabled: bool | None = None
    download_rate_limit: int | None = None
    upload_rate_limit: int | None = None
