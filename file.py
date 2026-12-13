import os
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(__file__).resolve().parent
OUTPUT_FOLDER = Path.home() / "Downloads" / "YouTube Ripper" if FROZEN else ROOT / "Outputs"


def open_output_folder(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
        raise OSError(f"Open this folder manually: {folder}")


def ensure_ffmpeg() -> None:
    if FROZEN:
        os.environ["PATH"] = str(ROOT / "bin") + os.pathsep + os.getenv("PATH", "")
    elif not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        import static_ffmpeg
        static_ffmpeg.add_paths()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise RuntimeError("Install FFmpeg and ffprobe, then retry.")
