"""CLI entrypoint for ShareDL (designed for Termux / Android Share & local CLI)."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from app.downloader import DownloadError, FORMAT_PRESETS, download_media, extract_url, fetch_info

PRESET_MENU: dict[str, str] = {
    "": "best",
    "1": "best",
    "2": "1080p",
    "3": "720p",
    "4": "audio",
}


def default_output_dir() -> Path:
    """Return Android shared Download/ShareDL when available, else ~/Downloads/ShareDL."""
    android_download = Path("/sdcard/Download")
    if android_download.exists():
        return android_download / "ShareDL"
    return Path.home() / "Downloads" / "ShareDL"


def unique_dest_path(dest_dir: Path, filename: str) -> Path:
    """Return a non-colliding destination path inside dest_dir."""
    candidate = dest_dir / filename
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        numbered = dest_dir / f"{stem} ({counter}){suffix}"
        if not numbered.exists():
            return numbered
        counter += 1


def resolve_preset_choice(choice: str) -> str | None:
    """Map interactive menu input or preset name to a valid preset key."""
    normalized = choice.strip().lower()
    if normalized in PRESET_MENU:
        return PRESET_MENU[normalized]
    if normalized in FORMAT_PRESETS:
        return normalized
    return None


def prompt_preset() -> str:
    """Prompt the user to pick a download preset in interactive Termux mode."""
    print("\nPilih format:")
    print("  1) Video Terbaik (MP4) [default]")
    print("  2) Video 1080p (MP4)")
    print("  3) Video 720p (MP4)")
    print("  4) Audio saja (MP3)")
    try:
        choice = input("Pilihan [1]: ")
    except EOFError:
        return "best"

    preset = resolve_preset_choice(choice)
    if preset is None:
        print("Pilihan tidak dikenal, memakai preset default (best).")
        return "best"
    return preset


def scan_android_media(file_path: Path) -> None:
    """Notify Android media scanner if running inside Termux."""
    scanner = shutil.which("termux-media-scan")
    if not scanner:
        return
    try:
        subprocess.run([scanner, str(file_path)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def run_download(raw_text: str, preset: str, output_dir: Path, show_info: bool = True) -> int:
    """Extract URL, download media, move to output_dir, and clean up temp files."""
    url = extract_url(raw_text)
    if not url:
        print("Error: Tidak ditemukan link http/https yang valid.", file=sys.stderr)
        return 1

    if show_info:
        try:
            info = fetch_info(url)
            print(f"[{info['platform']}] {info['title']}")
        except DownloadError:
            pass

    print(f"Mengunduh ({preset})...")
    temp_dir: Path | None = None
    try:
        file_path, temp_dir, filename = download_media(url, preset=preset)
        output_dir.mkdir(parents=True, exist_ok=True)
        dest_path = unique_dest_path(output_dir, filename)
        shutil.move(str(file_path), str(dest_path))
        scan_android_media(dest_path)
        size_mb = dest_path.stat().st_size / (1024 * 1024)
        print(f"Selesai! Tersimpan di: {dest_path} ({size_mb:.1f} MB)")
        return 0
    except DownloadError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        if temp_dir is not None:
            shutil.rmtree(temp_dir, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ShareDL CLI downloader")
    parser.add_argument("text", nargs="?", help="URL atau teks Share yang berisi URL")
    parser.add_argument(
        "-p",
        "--preset",
        choices=sorted(FORMAT_PRESETS.keys()),
        default=None,
        help="Preset kualitas (best, 1080p, 720p, audio)",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=None,
        help="Folder tujuan penyimpanan (default: /sdcard/Download/ShareDL atau ~/Downloads/ShareDL)",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Tampilkan menu pilihan format sebelum mengunduh",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    raw_text = args.text
    if not raw_text and not sys.stdin.isatty():
        raw_text = sys.stdin.read().strip()
    if not raw_text:
        try:
            raw_text = input("Tempel link video: ").strip()
        except EOFError:
            raw_text = ""

    preset = args.preset
    if preset is None:
        preset = prompt_preset() if args.interactive else "best"

    output_dir = args.output_dir or default_output_dir()
    return run_download(raw_text, preset=preset, output_dir=output_dir)


if __name__ == "__main__":
    raise SystemExit(main())
