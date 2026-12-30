"""Validate the report navigation and optionally export heading locations."""

import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader

BASE = Path(__file__).resolve().parent


def compact(value: str) -> str:
    return "".join(value.split())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=BASE / "report_source.md")
    parser.add_argument("--pdf", type=Path, default=BASE / "Mastermind_Game_System_SBA_Report.pdf")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    source = args.source.read_text(encoding="utf-8")
    report = PdfReader(args.pdf)
    if len(report.pages) != 75:
        raise ValueError("The report must contain 75 physical pages including the cover.")
    locations = {"Executive summary": 2}
    figures = []
    for n, section in enumerate(re.split(r"(?m)^# ", source)[1:], 6):
        locations[section.splitlines()[0]] = n
        figures.extend((s, n) for s in re.findall(r"(?m)^\[\[FIGURE:[^|]+\|(.+)\]\]$", section))
    pages = [compact(page.extract_text()) for page in report.pages]
    refs = {page.indirect_reference.idnum: n for n, page in enumerate(report.pages, 1)}
    for heading, n in locations.items():
        if not pages[n - 1].startswith(compact(heading)):
            raise ValueError(f"Incorrect heading on page {n}: {heading}")
    for caption, n in figures:
        if compact(caption) not in pages[n - 1]:
            raise ValueError(f"Missing figure on page {n}: {caption}")
    entries = list(locations.items())
    for n, expected in ((3, entries[:36]), (4, entries[36:]), (5, figures)):
        links = report.pages[n - 1]["/Annots"]
        for obj, (label, target) in zip(links, expected, strict=True):
            destination = obj.get_object()["/Dest"]
            if refs[destination[0].idnum] != target or compact(label) not in pages[n - 1]:
                raise ValueError(f"Broken navigation on page {n}: {label}")
    if args.output:
        args.output.write_text(json.dumps(locations, indent=2) + "\n", encoding="utf-8")
    print(f"Checked {len(locations)} section links and {len(figures)} figure links.")


if __name__ == "__main__":
    main()
