"""Run the local client and load online dependencies only on request."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from .app import MastermindCLI
from .localization import translate_local


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cipherboard local and online terminal client")
    parser.add_argument("--online", action="store_true", help="Open the complete online menu")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="Cipherboard API origin")
    parser.add_argument(
        "--product-origin",
        default="http://127.0.0.1:3000",
        help="GUI origin used by room authorization",
    )
    parser.add_argument(
        "--state-dir", type=Path, help="Parent directory for private per-server session files"
    )
    parser.add_argument(
        "--allow-http", action="store_true", help="Permit unencrypted HTTP on a trusted LAN"
    )
    parser.add_argument("--locale", choices=("en", "zh-Hant"), help="Interface language")
    args = parser.parse_args(argv)
    online_status = 0

    def online() -> None:
        nonlocal online_status
        try:
            from .online import OnlineCLI
            from .online_client import OnlineClient, OnlineError
        except ModuleNotFoundError as exc:
            if exc.name not in {"httpx", "websockets"}:
                raise
            print(
                translate_local(
                    "Online play requires the full installation. Run uv sync in the repository.",
                    args.locale or "en",
                )
            )
            online_status = 1
            return

        try:
            client = OnlineClient(
                args.api_url,
                product_origin=args.product_origin,
                state_dir=args.state_dir,
                allow_http=args.allow_http,
            )
            try:
                OnlineCLI(client, locale=args.locale).run()
            finally:
                client.close()
        except OnlineError as exc:
            print(f"{exc.code}: {exc}")
            online_status = 1
        except (OSError, ValueError):
            print("Check the server origin and private CLI session file permissions.")
            online_status = 1

    try:
        if args.online:
            online()
            return online_status
        return MastermindCLI(online_fn=online, locale=args.locale or "en").run()
    except (EOFError, KeyboardInterrupt):
        print(translate_local("\nSession ended safely.", args.locale or "en"))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
