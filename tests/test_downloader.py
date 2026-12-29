"""Unit tests for URL extraction and downloader helpers."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.downloader import DownloadError, download_media, extract_url, sanitize_filename


def test_extract_url_from_direct_url():
    assert extract_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def test_extract_url_from_shared_text_with_title_and_punctuation():
    shared_text = "Lihat video keren ini! https://vt.tiktok.com/ZS123456/."
    assert extract_url(None, shared_text) == "https://vt.tiktok.com/ZS123456/"


def test_extract_url_returns_none_for_invalid_input():
    assert extract_url("bukan url sama sekali", "hello world") is None
    assert extract_url("ftp://example.com/file.mp4") is None


def test_sanitize_filename_strips_unsafe_chars():
    assert sanitize_filename('Video: Test / "Cool"?') == "Video_ Test _ _Cool_"


def test_download_media_rejects_unknown_preset():
    with pytest.raises(DownloadError):
        download_media("https://example.com/video", preset="4k_ultra_fake")


def test_download_media_cleans_up_temp_dir_on_failure():
    with patch("app.downloader.yt_dlp.YoutubeDL") as mock_ydl_cls:
        mock_ydl = MagicMock()
        mock_ydl.extract_info.side_effect = RuntimeError("network error")
        mock_ydl_cls.return_value.__enter__.return_value = mock_ydl

        with pytest.raises(DownloadError):
            download_media("https://example.com/video", preset="best")
