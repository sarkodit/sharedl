"""Core yt-dlp wrapper and URL extraction utilities for ShareDL."""

from __future__ import annotations

import re
import shutil
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yt_dlp

URL_PATTERN = re.compile(r"https?://[^\s<>\"'\)\]]+", re.IGNORECASE)

FORMAT_PRESETS: dict[str, str] = {
    "best": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
    "1080p": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/bv*[height<=1080]+ba/b[height<=1080]/b",
    "720p": "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720][ext=mp4]/bv*[height<=720]+ba/b[height<=720]/b",
    "audio": "ba/b",
}


class DownloadError(Exception):
    """Raised when URL validation or media download fails."""


def extract_url(*candidates: str | None) -> str | None:
    """Extract the first valid HTTP/HTTPS URL from one or more shared text fields."""
    for raw in candidates:
        if not raw:
            continue
        match = URL_PATTERN.search(raw)
        if not match:
            continue
        url = match.group(0).rstrip(".,!?;:")
        parsed = urlparse(url)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            return url
    return None


def get_ffmpeg_location() -> str | None:
    """Return path to ffmpeg binary from PATH or bundled imageio-ffmpeg."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def sanitize_filename(name: str) -> str:
    """Sanitize filename for safe Content-Disposition headers across platforms."""
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "_", name).strip(" .")
    return cleaned[:120] or "sharedl_media"


def _base_ydl_opts() -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 3,
    }
    ffmpeg_path = get_ffmpeg_location()
    if ffmpeg_path:
        opts["ffmpeg_location"] = ffmpeg_path
    return opts


def fetch_info(url: str) -> dict[str, Any]:
    """Extract metadata for a media URL without downloading the file."""
    opts = _base_ydl_opts()
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        raise DownloadError(f"Gagal mengambil info video: {exc}") from exc

    if not info:
        raise DownloadError("Info video tidak ditemukan.")

    return {
        "title": info.get("title") or "Untitled Video",
        "thumbnail": info.get("thumbnail"),
        "duration": info.get("duration"),
        "uploader": info.get("uploader") or info.get("channel") or "",
        "platform": info.get("extractor_key") or info.get("extractor") or "Video",
        "webpage_url": info.get("webpage_url") or url,
    }


def download_media(url: str, preset: str = "best") -> tuple[Path, Path, str]:
    """Download media to a temporary directory and return (file_path, temp_dir, filename)."""
    if preset not in FORMAT_PRESETS:
        raise DownloadError(f"Preset tidak dikenal: {preset}")

    temp_dir = Path(tempfile.mkdtemp(prefix="sharedl_"))
    opts = _base_ydl_opts()
    opts["format"] = FORMAT_PRESETS[preset]
    opts["outtmpl"] = str(temp_dir / "%(title).80s.%(ext)s")
    opts["restrictfilenames"] = True

    if preset == "audio":
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        opts["merge_output_format"] = "mp4"

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if not info:
                raise DownloadError("Download gagal: tidak ada output.")

            requested = info.get("requested_downloads") or []
            candidate_path: Path | None = None
            if requested and requested[0].get("filepath"):
                candidate_path = Path(requested[0]["filepath"])
            else:
                prepared = Path(ydl.prepare_filename(info))
                if preset == "audio":
                    prepared = prepared.with_suffix(".mp3")
                elif not prepared.exists() and prepared.with_suffix(".mp4").exists():
                    prepared = prepared.with_suffix(".mp4")
                candidate_path = prepared

            if not candidate_path or not candidate_path.exists():
                files = [p for p in temp_dir.iterdir() if p.is_file()]
                if not files:
                    raise DownloadError("File hasil download tidak ditemukan.")
                candidate_path = max(files, key=lambda p: p.stat().st_size)

            ext = candidate_path.suffix or (".mp3" if preset == "audio" else ".mp4")
            title = info.get("title") or candidate_path.stem
            download_name = f"{sanitize_filename(title)}{ext}"
            return candidate_path, temp_dir, download_name
    except DownloadError:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise DownloadError(f"Gagal mengunduh media: {exc}") from exc
