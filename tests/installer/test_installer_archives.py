from __future__ import annotations

import stat
import zipfile
from pathlib import Path

from infra.installers.build_release_archives import build


def test_installer_archives_contain_launchers_and_sanitized_payload(tmp_path: Path) -> None:
    artifacts = build(tmp_path)

    assert [artifact.name for artifact in artifacts] == [
        "Cipherboard-macOS.zip",
        "Cipherboard-Windows.zip",
        "SHA256SUMS.txt",
    ]
    assert "Cipherboard-macOS.zip" in artifacts[2].read_text(encoding="utf-8")
    assert "Cipherboard-Windows.zip" in artifacts[2].read_text(encoding="utf-8")

    with zipfile.ZipFile(artifacts[0]) as archive:
        names = set(archive.namelist())
        assert "Install Cipherboard.command" in names
        assert "RELEASE.txt" in names
        compose = archive.read("payload/installer/docker-compose.yml").decode("utf-8")
        assert "MASTERMIND_SCORE_PATH: /app/data/high_scores.csv" in compose
        assert "../../data:/app/data" in compose
        assert "payload/apps/web/package.json" in names
        assert "payload/apps/api/mastermind_api/main.py" in names
        release_note = archive.read("RELEASE.txt").decode("utf-8")
        assert "Cipherboard v1.2.0" in release_note
        assert "Source commit:" in release_note
        duel_router = archive.read("payload/apps/api/mastermind_api/routers/rooms.py").decode(
            "utf-8"
        )
        assert 'f"mastermind:room:{room_id}:attempt"' in duel_router
        assert "payload/apps/cli/mastermind_cli/online.py" in names
        assert "payload/apps/cli/mastermind_cli/online_client.py" in names
        mode = archive.getinfo("Install Cipherboard.command").external_attr >> 16
        assert mode & stat.S_IXUSR

    with zipfile.ZipFile(artifacts[1]) as archive:
        names = set(archive.namelist())
        assert "Install Cipherboard.cmd" in names
        assert "Install-Cipherboard.ps1" in names
        assert "RELEASE.txt" in names
        assert "payload/installer/runtime/windows/cipherboard.cmd" in names
        assert not any("/.env" in name or "/node_modules/" in name for name in names)
        assert not any("/supabase/" in name for name in names)
        assert not any(name.endswith(".tsbuildinfo") for name in names)
