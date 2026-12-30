"""Build both distributed filenames from the same tracked Python sources."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
STUDENT = "6B_04_Chan_Yu_Shing"
FOLDER = ROOT / "submission" / STUDENT
LAUNCHER = f"{STUDENT}_main.py"


def source_files() -> dict[str, Path]:
    files = {LAUNCHER: FOLDER / LAUNCHER}
    for directory in ("apps/cli/mastermind_cli", "packages/mastermind_core/mastermind_core"):
        for path in sorted((ROOT / directory).glob("*.py")):
            files[path.relative_to(ROOT).as_posix()] = path
    for name in (
        "tests/core/test_boundaries.py",
        "tests/cli/test_app.py",
        "tests/cli/test_storage.py",
    ):
        files[name] = ROOT / name
    files["TASK_1_DESIGN.md"] = ROOT / "docs/sba/TASK_1_DESIGN.md"
    files["pytest.ini"] = FOLDER / "pytest.ini"
    files["SOURCE_FILE_MANIFEST.txt"] = FOLDER / "SOURCE_FILE_MANIFEST.txt"
    return files


def build() -> None:
    files = source_files()
    manifest = (
        f"""Mastermind Logic Lab  |  {STUDENT}

Extract the whole folder. Use Python 3.12 to 3.14 for offline play.
Windows: py {LAUNCHER}
macOS or Linux: python3 {LAUNCHER}
IDLE: open {LAUNCHER} and press F5.

The launcher locates both packages automatically. Results go to data/high_scores.csv.
Option 6 alone needs the full repository, online dependencies and a running API.
Optional tests with pytest installed: python -m pytest

Files
"""
        + "\n".join(files)
        + "\n"
    )
    files["SOURCE_FILE_MANIFEST.txt"].write_text(manifest, encoding="utf-8", newline="\n")
    source = FOLDER / f"{STUDENT}_Source_Revised.zip"
    with ZipFile(source, "w") as archive:
        for name, path in files.items():
            # Stable line endings and metadata keep builds identical across platforms.
            content = path.read_text(encoding="utf-8").encode("utf-8")
            entry = ZipInfo(name)
            entry.create_system = 3
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
    (FOLDER / f"{STUDENT}_Source.zip").write_bytes(source.read_bytes())


if __name__ == "__main__":
    build()
