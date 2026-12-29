# ShareDL — Instant Cross-Device Video Downloader Design

**Date:** 2026-12-29
**Status:** Proposed (Awaiting Approval)

## 1. Intent & Goals
Build a self-hosted, instant video downloader (`ShareDL`) that works across **Android, iOS, and PC/Desktop** directly from each platform's native **Share** flow, supporting YouTube, TikTok, Instagram, X/Twitter, Facebook, and 1000+ other sites via `yt-dlp`.

### Goals
- **One-tap Share on Android:** Installable PWA with Web Share Target API (`manifest.webmanifest` + Service Worker) so sharing from YouTube/TikTok/IG opens `ShareDL` and immediately resolves/downloads the video.
- **One-tap Share on iOS:** Clean REST API endpoint (`/api/download` & `/api/info`) + step-by-step Apple Shortcut recipe so iOS Share Sheet sends the URL and saves the resulting MP4/MP3 directly to Photos/Files.
- **Instant Desktop/Browser flow:** Web UI with auto-paste/URL detection, format selector (Best Video MP4, 1080p, 720p, Audio MP3), and a 1-click **Bookmarklet** for instant sharing from any browser tab.
- **Zero manual binary setup:** Python 3.12 backend (`FastAPI` + `yt-dlp` + `imageio-ffmpeg` fallback) inside a local `.venv`, plus a `Dockerfile` for optional VPS deployment.

### Non-Goals / Anti-Goals
- No user accounts, login, or database required.
- No reliance on fragile third-party public downloader APIs.
- No storing downloaded videos permanently on the server (streamed or cleaned up automatically after download).

## 2. Architecture & Approach
**Selected Approach:** Option 1 — Self-hosted Python `FastAPI` + `yt-dlp` backend serving a responsive **PWA** frontend and REST API.

### Components
1. **Backend (`app/main.py`, `app/downloader.py`)**
   - `GET /` — Serves the PWA web app; accepts `?url=...`, `?text=...`, `?title=...` query params from Android Web Share Target (extracting the first valid URL from shared text, since YouTube/TikTok often put title + URL in `text`).
   - `POST /api/info` — Validates URL, runs `yt-dlp` metadata extraction (`extract_info(..., download=False)`), returns title, thumbnail, duration, platform, and available quality presets (`best`, `1080p`, `720p`, `audio`).
   - `GET /api/download` — Downloads to a temporary directory (using `yt-dlp` + `ffmpeg` for merging video/audio), streams the file as `Content-Disposition: attachment`, and cleans up the temp file via background task after response completes.
   - `GET /api/shortcuts-config` / Setup modal — Shows ready-to-copy endpoint URL & instructions for **iOS Shortcuts** and **Desktop Bookmarklet**.
2. **Frontend PWA (`app/static/`)**
   - `index.html`, `styles.css`, `app.js` — Clean dark-mode mobile-first UI. Auto-detects shared URLs from query params (`/?url=...` or `/?text=...`) and immediately fetches video info or triggers instant download if `auto=1`.
   - `manifest.webmanifest` — Configures `share_target` (`action: "/"`, `method: "GET"`, `params: { title, text, url }`) and PWA icons.
   - `sw.js` — Minimal Service Worker required for Chrome/Android PWA installability and Share Target registration.
3. **Deployment & Launcher**
   - `run.ps1` / `run.bat` for 1-click local startup on Windows.
   - `Dockerfile` + `requirements.txt` for easy VPS/cloud hosting (HTTPS is required for PWA Share Target on non-localhost devices).

## 3. Key Constraints
- **HTTPS requirement for Android PWA:** Browsers only allow PWA installation + Web Share Target on `localhost` or `https://` origins. Local testing works on `http://localhost:8000`, while accessing from a phone over the internet/LAN requires HTTPS (e.g., via Tailscale Serve, Cloudflare Tunnel, ngrok, or a VPS with reverse proxy).
- **URL Extraction:** Mobile apps (especially YouTube & TikTok) frequently pass `"Check out this video https://..."` in the `text` parameter rather than `url`. The parser must regex-extract the URL from `url` or `text`.
