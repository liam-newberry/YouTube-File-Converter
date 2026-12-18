"""Single-video lookup and conversion, independent of the Qt interface."""
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests
import yt_dlp


def video_id(text: str) -> str:
    text = text.strip()
    url = urlsplit(text if "://" in text else "https://" + text)
    host = url.netloc.lower()
    path = url.path.rstrip("/")
    candidate = ""
    if host in {"youtu.be", "www.youtu.be"}:
        candidate = path[1:]
    elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
        if path == "/watch":
            candidate = parse_qs(url.query).get("v", [""])[0]
        elif path.startswith(("/embed/", "/shorts/", "/live/", "/v/")):
            candidate = path.split("/", 2)[2]
    if url.scheme not in {"http", "https"} or not re.fullmatch(r"[A-Za-z0-9_-]{11}", candidate):
        raise ValueError("Enter a YouTube video link, including the video ID.")
    return candidate


@dataclass(frozen=True)
class Choice:
    label: str
    selector: str
    audio_only: bool = False


def choices(formats: list[dict]) -> list[Choice]:
    # yt-dlp orders streams from least to most preferred.
    audio = any(f.get("acodec") not in (None, "none") for f in formats)
    separate = any(f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")
                   for f in formats)
    videos = {}
    for stream in formats:
        width, height = stream.get("width"), stream.get("height")
        fid = stream.get("format_id")
        if (stream.get("ext") != "mp4" or stream.get("vcodec") in (None, "none")
                or not height or not fid or stream.get("has_drm")):
            continue
        if stream.get("acodec") in (None, "none"):
            if not separate:
                continue
            fid = f"{fid}+bestaudio[ext=m4a]/{fid}+bestaudio"
        size = f"{width} × {height}" if width else f"{height}p"
        videos[height, width or 0] = Choice(f"MP4   ·   {size}", fid)
    result = [videos[key] for key in sorted(videos, reverse=True)]
    if audio:
        result.append(Choice("MP3   ·   Audio only, 192 kbps", "bestaudio/best", True))
    if not result:
        raise ValueError("No compatible audio or video streams were found.")
    return result


def options() -> dict:
    opts = dict(quiet=True, no_warnings=True, noplaylist=True, socket_timeout=15,
                retries=2, fragment_retries=2, extractor_retries=2)
    if shutil.which("node"):
        opts["js_runtimes"] = {"deno": {}, "node": {}}
    return opts


def lookup(link: str):
    with yt_dlp.YoutubeDL(options()) as client:
        info = client.extract_info(link, download=False)
    if info.get("is_live"):
        raise ValueError("Choose a recorded video. Live streams are still in progress.")
    available = choices(info.get("formats") or [])
    thumbnail = b""
    try:
        response = requests.get(f"https://img.youtube.com/vi/{info['id']}/mqdefault.jpg", timeout=5)
        if response.ok:
            thumbnail = response.content
    except requests.RequestException:
        pass
    return info.get("title") or info["id"], thumbnail, available


def download(link: str, choice: Choice, folder: Path, hook) -> None:
    """Save the video into `folder`. Unfinished, separate audio and video, and half-merged files are
    kept in a scratch folder that is deleted afterwards, so only the finished file ever appears in
    `folder`. Raise yt_dlp.utils.DownloadCancelled from `hook` to stop; the scratch folder is still removed."""
    folder.mkdir(parents=True, exist_ok=True)
    opts = options()
    # yt-dlp can cache a failed PATH lookup before static-ffmpeg is initialized.
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        opts["ffmpeg_location"] = str(Path(ffmpeg).absolute())
    opts.update(format=choice.selector,
                outtmpl="%(title).120B [%(id)s] %(height|audio)s.%(ext)s",
                overwrites=False, progress_hooks=[hook], postprocessor_hooks=[hook], noprogress=True)
    if choice.audio_only:
        opts["outtmpl"] = "%(title).120B [%(id)s] audio.%(ext)s"
        opts["postprocessors"] = [dict(key="FFmpegExtractAudio", preferredcodec="mp3",
                                       preferredquality="192", nopostoverwrites=True)]
    else:
        opts["merge_output_format"] = "mp4"
    # The scratch folder is in the system temp location, not next to the output, and is removed on any exit.
    with tempfile.TemporaryDirectory(prefix="youtube-ripper-") as scratch:
        opts["paths"] = {"home": str(folder), "temp": scratch}
        with yt_dlp.YoutubeDL(opts) as client:
            if client.download([link]):
                raise RuntimeError("Download failed. Check the connection and retry.")
