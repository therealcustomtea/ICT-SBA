# Mastermind Game System SBA report v1.2.0

The [75-page PDF](Mastermind_Game_System_SBA_Report.pdf) is the fixed-layout submission copy. The [editable Word report](Mastermind_Game_System_SBA_Report.docx) uses the same 70 sections, executive summary and 34 figures. Page counts include the cover, contents and figure index. Text and tables are monochrome, and pages have no running header or footer.

The release identifies CHAN, YU SHING, Class 6B, No. 4. The local game, daily practice and networked service have separate evidence in the [manuscript](report_source.md). The cover and summary are defined in [the builder](build_report.py).

## Rebuild and verify

From this directory, use Python 3.13 with python-docx, Pillow, ReportLab and pypdf. For the reference typography use Arial and Consolas on Windows. The PDF generator also recognises the macOS system fonts and Linux Liberation or DejaVu fonts. Pagination in an editor can vary with font availability.

```console
python generate_report_assets.py
python build_report.py
python extract_page_map.py --output page-map.json
```

The optional page map records the physical location of each heading. The checker verifies all 105 internal destinations. The builder also accepts `--out DIRECTORY` for a separate preview. The fixed PDF is the reference for printing.

## Verification evidence

- [Measurement summary](verification.json) records the application baseline, the [Linux run](https://github.com/therealcustomtea/ICT-SBA/actions/runs/52774931550) and the separate Windows selection. The Windows percentages include the CLI. The Linux coverage measurement targets the core alone.
- [Terminal extracts](capture_extracts.json) contain scripted inputs and captured responses from the extracted game, with repeated menus and empty hand-off lines condensed. Ada, Bea, Cal and Test are fixture names.
- From the repository root, run `uv run python docs/sba/mastermind-game-system-report/check_feedback.py` for the independent 390,625-pair check. This covers four positions and five colours with repeats.
- Run `uv run python docs/sba/mastermind-game-system-report/check_examples.py` from the repository root to compare report tables with the application. The checks include invalid settings, the manual’s two-black and one-white example, score versions, time boundaries and ranking ties.
- The peer decisions come from [the issue-resolution record](../../../submission/6B_04_Chan_Yu_Shing/Issue_Resolution_Status.md). Section 6.11 is a proposed usability protocol. No participant ratings or completion times were collected.
