from pathlib import Path

from app import cli


def test_unique_dest_path_avoids_overwrite(tmp_path: Path) -> None:
    first = cli.unique_dest_path(tmp_path, "video.mp4")
    assert first == tmp_path / "video.mp4"

    first.write_bytes(b"a")
    second = cli.unique_dest_path(tmp_path, "video.mp4")
    assert second == tmp_path / "video (1).mp4"

    second.write_bytes(b"b")
    third = cli.unique_dest_path(tmp_path, "video.mp4")
    assert third == tmp_path / "video (2).mp4"


def test_resolve_preset_choice() -> None:
    assert cli.resolve_preset_choice("") == "best"
    assert cli.resolve_preset_choice("1") == "best"
    assert cli.resolve_preset_choice("2") == "1080p"
    assert cli.resolve_preset_choice("3") == "720p"
    assert cli.resolve_preset_choice("4") == "audio"
    assert cli.resolve_preset_choice("audio") == "audio"
    assert cli.resolve_preset_choice("99") is None


def test_run_download_moves_file_and_cleans_temp_dir(tmp_path: Path, monkeypatch) -> None:
    temp_dir = tmp_path / "tmp_dl"
    temp_dir.mkdir()
    src_file = temp_dir / "raw.mp4"
    src_file.write_bytes(b"video-data")
    out_dir = tmp_path / "out"

    scanned: list[Path] = []

    monkeypatch.setattr(cli, "download_media", lambda url, preset="best": (src_file, temp_dir, "My Video.mp4"))
    monkeypatch.setattr(cli, "scan_android_media", lambda path: scanned.append(path))

    code = cli.run_download("Lihat ini https://youtu.be/dQw4w9WgXcQ!", preset="720p", output_dir=out_dir, show_info=False)

    assert code == 0
    dest = out_dir / "My Video.mp4"
    assert dest.exists()
    assert dest.read_bytes() == b"video-data"
    assert not temp_dir.exists()
    assert scanned == [dest]


def test_run_download_rejects_invalid_url(tmp_path: Path, monkeypatch) -> None:
    called = False

    def fake_download(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("Should not be called")

    monkeypatch.setattr(cli, "download_media", fake_download)
    code = cli.run_download("teks tanpa link", preset="best", output_dir=tmp_path, show_info=False)

    assert code == 1
    assert not called
