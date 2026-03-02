import json
from pydantic import BaseModel
from config import SETTINGS_FILE, DEFAULT_DOWNLOAD_DIR


class BackendSettings(BaseModel):
    download_dir: str = DEFAULT_DOWNLOAD_DIR
    listen_port: int = 6881
    max_connections: int = 200
    max_connections_per_torrent: int = 50
    max_uploads: int = -1
    download_rate_limit: int = 0
    upload_rate_limit: int = 0
    dht_enabled: bool = True
    lsd_enabled: bool = True
    pex_enabled: bool = True

    def save(self):
        SETTINGS_FILE.write_text(self.model_dump_json(indent=2))

    @classmethod
    def load(cls) -> "BackendSettings":
        if SETTINGS_FILE.exists():
            data = json.loads(SETTINGS_FILE.read_text())
            return cls(**data)
        settings = cls()
        settings.save()
        return settings
