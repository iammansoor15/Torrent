from pydantic import BaseModel


class TorrentStatusResponse(BaseModel):
    info_hash: str
    name: str
    state: str
    progress: float
    download_rate: int
    upload_rate: int
    total_download: int
    total_upload: int
    total_wanted: int
    total_wanted_done: int
    num_peers: int
    num_seeds: int
    save_path: str
    is_paused: bool
    is_finished: bool
    is_seeding: bool
    sequential_download: bool
    queue_position: int
    eta_seconds: int
    added_time: int
    completed_time: int
    current_tracker: str
    download_limit: int
    upload_limit: int
    error: str | None = None


class TorrentListResponse(BaseModel):
    torrents: list[TorrentStatusResponse]


class PeerInfoResponse(BaseModel):
    ip: str
    port: int
    client: str
    country: str
    download_rate: int
    upload_rate: int
    progress: float
    flags: str


class TrackerInfoResponse(BaseModel):
    url: str
    tier: int
    status: str
    peers: int
    message: str


class FileInfoResponse(BaseModel):
    index: int
    name: str
    path: str
    size: int
    progress: float
    priority: int


class TorrentDetailResponse(BaseModel):
    status: TorrentStatusResponse
    files: list[FileInfoResponse]
    peers: list[PeerInfoResponse]
    trackers: list[TrackerInfoResponse]
    pieces: list[bool]
    num_pieces: int
    piece_length: int


class SettingsResponse(BaseModel):
    download_dir: str
    listen_port: int
    max_connections: int
    max_connections_per_torrent: int
    max_uploads: int
    download_rate_limit: int
    upload_rate_limit: int
    dht_enabled: bool


class HealthResponse(BaseModel):
    status: str
    version: str
    uptime_seconds: float
