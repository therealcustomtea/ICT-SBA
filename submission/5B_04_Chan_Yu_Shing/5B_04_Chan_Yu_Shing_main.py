"""Launch the local game from either the extracted folder or the repository."""

import sys
from pathlib import Path


def run() -> int:
    folder = Path(__file__).resolve().parent
    root = folder if (folder / "apps/cli").is_dir() else folder.parents[1]
    for relative in ("apps/cli", "packages/mastermind_core"):
        path = str(root / relative)
        if path not in sys.path:
            sys.path.insert(0, path)

    from mastermind_cli.__main__ import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
