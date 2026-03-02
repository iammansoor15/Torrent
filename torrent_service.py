import time
import libtorrent as lt
from session_manager import SessionManager
from models.responses import (
    TorrentStatusResponse,
    PeerInfoResponse,
    TrackerInfoResponse,
    FileInfoResponse,
    TorrentDetailResponse,
)

STATE_MAP = {
    lt.torrent_status.states.checking_files: "checking_files",
    lt.torrent_status.states.downloading_metadata: "downloading_metadata",
    lt.torrent_status.states.downloading: "downloading",
    lt.torrent_status.states.finished: "finished",
    lt.torrent_status.states.seeding: "seeding",
    lt.torrent_status.states.checking_resume_data: "checking_resume_data",
}


class TorrentService:
    def __init__(self, session_manager: SessionManager):
        self._sm = session_manager

    def add_from_magnet(
        self, magnet_uri: str, save_path: str | None = None, sequential: bool = False
    ) -> str:
        params = lt.parse_magnet_uri(magnet_uri)
        params.save_path = save_path or self._sm.settings.download_dir
        handle = self._sm.add_torrent(params)
        if sequential:
            handle.set_sequential_download(True)
        return str(handle.info_hash())

    def add_from_file(
        self,
        file_bytes: bytes,
        save_path: str | None = None,
        sequential: bool = False,
        file_priorities: list[int] | None = None,
    ) -> str:
        ti = lt.torrent_info(lt.bdecode(file_bytes))
        params = lt.add_torrent_params()
        params.ti = ti
        params.save_path = save_path or self._sm.settings.download_dir
        if file_priorities:
            params.file_priorities = file_priorities
        handle = self._sm.add_torrent(params)
        if sequential:
            handle.set_sequential_download(True)
        return str(handle.info_hash())

    def remove(self, info_hash: str, delete_files: bool = False):
        self._sm.remove_torrent(info_hash, delete_files)

    def pause(self, info_hash: str):
        handle = self._sm.get_handle(info_hash)
        if handle and handle.is_valid():
            handle.pause()

    def resume(self, info_hash: str):
        handle = self._sm.get_handle(info_hash)
        if handle and handle.is_valid():
            handle.resume()

    def get_all_statuses(self) -> list[TorrentStatusResponse]:
        result = []
        for info_hash, handle in self._sm.get_all_handles().items():
            try:
                status = self._build_status(info_hash, handle)
                result.append(status)
            except Exception:
                pass
        return result

    def get_status(self, info_hash: str) -> TorrentStatusResponse | None:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return None
        return self._build_status(info_hash, handle)

    def get_detail(self, info_hash: str) -> TorrentDetailResponse | None:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return None

        status = self._build_status(info_hash, handle)
        files = self._get_files(handle)
        peers = self._get_peers(handle)
        trackers = self._get_trackers(handle)

        s = handle.status()
        pieces = []
        num_pieces = 0
        piece_length = 0

        if s.has_metadata:
            ti = handle.get_torrent_info()
            num_pieces = ti.num_pieces()
            piece_length = ti.piece_length()
            piece_info = s.pieces
            pieces = [piece_info[i] for i in range(num_pieces)]

        return TorrentDetailResponse(
            status=status,
            files=files,
            peers=peers,
            trackers=trackers,
            pieces=pieces,
            num_pieces=num_pieces,
            piece_length=piece_length,
        )

    def get_peers(self, info_hash: str) -> list[PeerInfoResponse]:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return []
        return self._get_peers(handle)

    def get_trackers(self, info_hash: str) -> list[TrackerInfoResponse]:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return []
        return self._get_trackers(handle)

    def get_files(self, info_hash: str) -> list[FileInfoResponse]:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return []
        return self._get_files(handle)

    def get_pieces(self, info_hash: str) -> dict:
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return {"pieces": [], "count": 0, "length": 0}

        s = handle.status()
        if not s.has_metadata:
            return {"pieces": [], "count": 0, "length": 0}

        ti = handle.get_torrent_info()
        num_pieces = ti.num_pieces()
        piece_info = s.pieces
        return {
            "pieces": [piece_info[i] for i in range(num_pieces)],
            "count": num_pieces,
            "length": ti.piece_length(),
        }

    def set_file_priorities(self, info_hash: str, priorities: list[int]):
        handle = self._sm.get_handle(info_hash)
        if handle and handle.is_valid():
            handle.prioritize_files(priorities)

    def set_speed_limit(
        self, info_hash: str, download_limit: int = 0, upload_limit: int = 0
    ):
        handle = self._sm.get_handle(info_hash)
        if handle and handle.is_valid():
            handle.set_download_limit(download_limit)
            handle.set_upload_limit(upload_limit)

    def set_sequential(self, info_hash: str, enabled: bool):
        handle = self._sm.get_handle(info_hash)
        if handle and handle.is_valid():
            handle.set_sequential_download(enabled)

    def set_queue_position(self, info_hash: str, action: str):
        handle = self._sm.get_handle(info_hash)
        if not handle or not handle.is_valid():
            return
        if action == "up":
            handle.queue_position_up()
        elif action == "down":
            handle.queue_position_down()
        elif action == "top":
            handle.queue_position_top()
        elif action == "bottom":
            handle.queue_position_bottom()

    def _build_status(
        self, info_hash: str, handle: lt.torrent_handle
    ) -> TorrentStatusResponse:
        s = handle.status()

        state_str = STATE_MAP.get(s.state, "unknown")
        if s.paused and not s.auto_managed:
            state_str = "paused"
        elif s.errc.value() != 0:
            state_str = "error"

        eta = -1
        if s.download_rate > 0 and s.total_wanted > s.total_wanted_done:
            remaining = s.total_wanted - s.total_wanted_done
            eta = int(remaining / s.download_rate)

        return TorrentStatusResponse(
            info_hash=info_hash,
            name=s.name if s.name else info_hash,
            state=state_str,
            progress=s.progress,
            download_rate=s.download_rate,
            upload_rate=s.upload_rate,
            total_download=s.total_download,
            total_upload=s.total_upload,
            total_wanted=s.total_wanted,
            total_wanted_done=s.total_wanted_done,
            num_peers=s.num_peers,
            num_seeds=s.num_seeds,
            save_path=s.save_path,
            is_paused=s.paused,
            is_finished=s.is_finished,
            is_seeding=s.is_seeding,
            sequential_download=s.sequential_download,
            queue_position=s.queue_position,
            eta_seconds=eta,
            added_time=int(s.added_time),
            completed_time=int(s.completed_time),
            current_tracker=s.current_tracker,
            download_limit=handle.download_limit(),
            upload_limit=handle.upload_limit(),
            error=str(s.errc.message()) if s.errc.value() != 0 else None,
        )

    def _get_peers(self, handle: lt.torrent_handle) -> list[PeerInfoResponse]:
        peers = []
        for p in handle.get_peer_info():
            peers.append(
                PeerInfoResponse(
                    ip=p.ip[0],
                    port=p.ip[1],
                    client=p.client,
                    country="",
                    download_rate=p.down_speed,
                    upload_rate=p.up_speed,
                    progress=p.progress,
                    flags=str(p.flags),
                )
            )
        return peers

    def _get_trackers(self, handle: lt.torrent_handle) -> list[TrackerInfoResponse]:
        trackers = []
        for t in handle.trackers():
            status = "working"
            if t.verified:
                status = "verified"
            trackers.append(
                TrackerInfoResponse(
                    url=t.url,
                    tier=t.tier,
                    status=status,
                    peers=0,
                    message=t.message if hasattr(t, "message") else "",
                )
            )
        return trackers

    def _get_files(self, handle: lt.torrent_handle) -> list[FileInfoResponse]:
        s = handle.status()
        if not s.has_metadata:
            return []

        ti = handle.get_torrent_info()
        fs = ti.files()
        file_progress = handle.file_progress()
        file_priorities = handle.get_file_priorities()
        files = []
        for i in range(fs.num_files()):
            size = fs.file_size(i)
            progress = file_progress[i] / size if size > 0 else 1.0
            files.append(
                FileInfoResponse(
                    index=i,
                    name=fs.file_name(i),
                    path=fs.file_path(i),
                    size=size,
                    progress=progress,
                    priority=file_priorities[i],
                )
            )
        return files
