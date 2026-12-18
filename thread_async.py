import logging
import threading

from PySide6.QtCore import QObject, QRunnable, Signal
from yt_dlp.utils import DownloadCancelled

from file import ensure_ffmpeg
from youtube import download, lookup


class Signals(QObject):
    finished = Signal(object)
    error = Signal(str)
    progress = Signal(int, str)


class Worker(QRunnable):
    def __init__(self, link, choice=None, folder=None):
        super().__init__()
        self.signals = Signals()
        self.link = link
        self.choice = choice
        self.folder = folder
        self.last_update = None
        self.cancelled = threading.Event()

    def cancel(self):
        """Stop at the next progress update. A lookup cannot be interrupted, so its result is dropped."""
        self.cancelled.set()

    def hook(self, event):
        if self.cancelled.is_set():
            raise DownloadCancelled("Cancelled")
        if event["status"] == "finished":
            update = (-1, "Processing media…")
        elif event["status"] == "downloading":
            total = event.get("total_bytes") or event.get("total_bytes_estimate")
            percent = min(99, int(100 * event.get("downloaded_bytes", 0) / total)) if total else -1
            audio = event.get("info_dict", {}).get("vcodec") == "none"
            update = (percent, "Downloading audio…" if audio else "Downloading video…")
        else:
            return
        if update != self.last_update:
            self.signals.progress.emit(*update)
            self.last_update = update

    def run(self):
        try:
            if self.choice is None:
                result = lookup(self.link)
            else:
                ensure_ffmpeg()
                result = download(self.link, self.choice, self.folder, self.hook)
        except Exception as exc:
            if self.cancelled.is_set():
                return # the user already moved on, so there is nothing to report
            logging.exception("Media operation failed")
            self.signals.error.emit(str(exc).removeprefix("ERROR: ")[:240] or "Please retry.")
        else:
            if not self.cancelled.is_set():
                self.signals.finished.emit(result)
