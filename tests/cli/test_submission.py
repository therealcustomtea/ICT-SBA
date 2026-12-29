"""Check the files an assessor actually receives, without an installed package."""

import csv
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

from submission.build_source import FOLDER, LAUNCHER, STUDENT, source_files


def test_archive_matches_sources_and_launches_from_another_folder(tmp_path: Path) -> None:
    archive = FOLDER / f"{STUDENT}_Source_Revised.zip"
    assert archive.read_bytes() == (FOLDER / f"{STUDENT}_Source.zip").read_bytes()
    extracted = tmp_path / "game folder"
    with ZipFile(archive) as bundle:
        files = source_files()
        assert set(bundle.namelist()) == set(files)
        for name, path in files.items():
            assert bundle.read(name).decode("utf-8") == path.read_text(encoding="utf-8"), name
        bundle.extractall(extracted)
    for launcher in (FOLDER / LAUNCHER, extracted / LAUNCHER):
        script = "1\n-Alex\n5\n5\n3\n1\ny\ny\nRGB\nRGB\n2\n6\n5\n"
        result = subprocess.run(  # noqa: S603
            [sys.executable, "-I", "-S", "-X", "utf8", str(launcher)],
            cwd=tmp_path,
            input=script if launcher.parent == extracted else "5\n",
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=True,
        )
        assert "Thanks for playing." in result.stdout
        assert not result.stderr
        if launcher.parent == extracted:
            assert "Code broken" in result.stdout and "-Alex" in result.stdout
            assert "Online play requires" in result.stdout
    assert not (tmp_path / "data").exists()
    with (extracted / "data/high_scores.csv").open(encoding="utf-8", newline="") as handle:
        (row,) = csv.DictReader(handle)
    assert row["result"] == "won" and row["player_name"] == "'-Alex"
