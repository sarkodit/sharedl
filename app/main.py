"""FastAPI application for ShareDL."""

from __future__ import annotations

import shutil
from pathlib import Path
from urllib.parse import quote

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.downloader import (
    FORMAT_PRESETS,
    DownloadError,
    download_media,
    extract_url,
    fetch_info,
    get_ffmpeg_location,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="ShareDL", version="1.0.0")


class InfoRequest(BaseModel):
    url: str | None = None
    text: str | None = None


def _cleanup_dir(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


@app.get("/api/health")
def health() -> dict[str, object]:
    """Return service health and ffmpeg availability."""
    return {
        "status": "ok",
        "ffmpeg": get_ffmpeg_location() is not None,
        "presets": list(FORMAT_PRESETS.keys()),
    }


@app.post("/api/info")
async def api_info(payload: InfoRequest) -> JSONResponse:
    """Extract metadata for a shared or pasted URL."""
    resolved_url = extract_url(payload.url, payload.text)
    if not resolved_url:
        raise HTTPException(status_code=400, detail="URL tidak valid atau tidak ditemukan.")

    try:
        info = await run_in_threadpool(fetch_info, resolved_url)
    except DownloadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return JSONResponse(info)


@app.get("/api/download")
async def api_download(
    background_tasks: BackgroundTasks,
    url: str | None = Query(default=None),
    text: str | None = Query(default=None),
    preset: str = Query(default="best"),
) -> FileResponse:
    """Download media and stream it as an attachment, cleaning up temp files afterwards."""
    resolved_url = extract_url(url, text)
    if not resolved_url:
        raise HTTPException(status_code=400, detail="URL tidak valid atau tidak ditemukan.")

    if preset not in FORMAT_PRESETS:
        raise HTTPException(status_code=400, detail=f"Preset harus salah satu dari: {', '.join(FORMAT_PRESETS)}")

    try:
        file_path, temp_dir, download_name = await run_in_threadpool(download_media, resolved_url, preset)
    except DownloadError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    background_tasks.add_task(_cleanup_dir, temp_dir)
    media_type = "audio/mpeg" if preset == "audio" else "video/mp4"
    ascii_fallback = download_name.encode("ascii", "ignore").decode("ascii") or "sharedl_media"
    utf8_name = quote(download_name)

    return FileResponse(
        path=file_path,
        media_type=media_type,
        headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{utf8_name}",
            "X-Content-Type-Options": "nosniff",
        },
    )


@app.get("/manifest.webmanifest")
def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
