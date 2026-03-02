import threading
import time
import logging
import libtorrent as lt
from pathlib import Path
from config import SESSION_STATE_FILE, RESUME_DATA_DIR, ALERT_POLL_INTERVAL
from models.settings import BackendSettings

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self):
        self._session: lt.session | None = None
        self._settings: BackendSettings = BackendSettings.load()
        self._handles: dict[str, lt.torrent_handle] = {}
        self._lock = threading.Lock()
        self._running = False
        self._alert_thread: threading.Thread | None = None

    @property
    def session(self) -> lt.session:
        return self._session

    @property
    def settings(self) -> BackendSettings:
        return self._settings

    def start(self):
        self._session = lt.session()
        self._apply_settings(self._settings)

        if SESSION_STATE_FILE.exists():
            try:
                state_data = SESSION_STATE_FILE.read_bytes()
                state_dict = lt.bdecode(state_data)
                self._session.load_state(state_dict)
                logger.info("Loaded session state from disk")
            except Exception as e:
                logger.warning(f"Failed to load session state: {e}")

        self._session.set_alert_mask(
            lt.alert.category_t.status_notification
            | lt.alert.category_t.error_notification
            | lt.alert.category_t.storage_notification
            | lt.alert.category_t.progress_notification
        )

        self._restore_torrents()

        self._running = True
        self._alert_thread = threading.Thread(target=self._alert_loop, daemon=True)
        self._alert_thread.start()
        logger.info("Session started")

    def stop(self):
        self._running = False
        if self._alert_thread:
            self._alert_thread.join(timeout=3)

        if self._session:
            self._save_all_resume_data()
            self._save_session_state()
            del self._session
            self._session = None
        logger.info("Session stopped")

    def _apply_settings(self, settings: BackendSettings):
        s = self._session.get_settings()
        s["listen_interfaces"] = f"0.0.0.0:{settings.listen_port}"
        s["connections_limit"] = settings.max_connections
        s["unchoke_slots_limit"] = settings.max_uploads
        s["download_rate_limit"] = settings.download_rate_limit
        s["upload_rate_limit"] = settings.upload_rate_limit
        s["enable_dht"] = settings.dht_enabled
        s["enable_lsd"] = settings.lsd_enabled
        self._session.apply_settings(s)

    def update_settings(self, settings: BackendSettings):
        with self._lock:
            self._settings = settings
            self._apply_settings(settings)
            settings.save()

    def add_torrent(self, params: lt.add_torrent_params) -> lt.torrent_handle:
        with self._lock:
            handle = self._session.add_torrent(params)
            info_hash = str(handle.info_hash())
            self._handles[info_hash] = handle
            return handle

    def remove_torrent(self, info_hash: str, delete_files: bool = False):
        with self._lock:
            handle = self._handles.pop(info_hash, None)
            if handle:
                options = lt.session.delete_files if delete_files else 0
                self._session.remove_torrent(handle, options)
                resume_file = RESUME_DATA_DIR / f"{info_hash}.fastresume"
                if resume_file.exists():
                    resume_file.unlink()

    def get_handle(self, info_hash: str) -> lt.torrent_handle | None:
        return self._handles.get(info_hash)

    def get_all_handles(self) -> dict[str, lt.torrent_handle]:
        return dict(self._handles)

    def _save_session_state(self):
        try:
            state = self._session.save_state()
            state_bytes = lt.bencode(state)
            SESSION_STATE_FILE.write_bytes(state_bytes)
            logger.info("Session state saved")
        except Exception as e:
            logger.error(f"Failed to save session state: {e}")

    def _save_all_resume_data(self):
        with self._lock:
            for info_hash, handle in self._handles.items():
                try:
                    if not handle.is_valid():
                        continue
                    handle.save_resume_data(
                        lt.save_resume_flags_t.save_info_dict
                    )
                except Exception as e:
                    logger.warning(f"Failed to request resume data for {info_hash}: {e}")

            # Process save_resume_data_alert responses
            deadline = time.time() + 5
            pending = len(self._handles)
            while pending > 0 and time.time() < deadline:
                alerts = self._session.pop_alerts()
                for alert in alerts:
                    if isinstance(alert, lt.save_resume_data_alert):
                        info_hash = str(alert.handle.info_hash())
                        resume_file = RESUME_DATA_DIR / f"{info_hash}.fastresume"
                        try:
                            data = lt.write_resume_data_buf(alert.params)
                            resume_file.write_bytes(data)
                        except Exception as e:
                            logger.warning(f"Failed to save resume data for {info_hash}: {e}")
                        pending -= 1
                    elif isinstance(alert, lt.save_resume_data_failed_alert):
                        pending -= 1
                if pending > 0:
                    time.sleep(0.1)
        logger.info("All resume data saved")

    def _restore_torrents(self):
        for resume_file in RESUME_DATA_DIR.glob("*.fastresume"):
            try:
                data = resume_file.read_bytes()
                params = lt.read_resume_data(data)
                handle = self._session.add_torrent(params)
                info_hash = str(handle.info_hash())
                self._handles[info_hash] = handle
                logger.info(f"Restored torrent: {info_hash}")
            except Exception as e:
                logger.warning(f"Failed to restore {resume_file.name}: {e}")

    def _alert_loop(self):
        while self._running:
            try:
                self._session.wait_for_alert(int(ALERT_POLL_INTERVAL * 1000))
                alerts = self._session.pop_alerts()
                for alert in alerts:
                    if isinstance(alert, lt.save_resume_data_alert):
                        info_hash = str(alert.handle.info_hash())
                        resume_file = RESUME_DATA_DIR / f"{info_hash}.fastresume"
                        try:
                            data = lt.write_resume_data_buf(alert.params)
                            resume_file.write_bytes(data)
                        except Exception:
                            pass
                    elif isinstance(alert, lt.torrent_error_alert):
                        logger.error(f"Torrent error: {alert.message()}")
            except Exception as e:
                if self._running:
                    logger.error(f"Alert loop error: {e}")
                    time.sleep(1)
