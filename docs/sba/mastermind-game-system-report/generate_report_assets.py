#!/usr/bin/env python3
# ruff: noqa: E501
"""Generate diagrams, charts, code captures, and terminal figures for the SBA report."""

from __future__ import annotations

import json
import math
import textwrap
from itertools import pairwise
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1800, 1050
INK = "#2D2422"
BROWN = "#513A34"
CORAL = "#E56B5D"
BLUE = "#4BA9C8"
YELLOW = "#E7B84B"
GREEN = "#568A73"
RED = "#B84C4C"
IVORY = "#FBF7EF"
PAPER = "#FFFFFF"
MUTED = "#756B67"
LINE = "#D7CEC5"
PALE_BLUE = "#EAF5F8"
PALE_CORAL = "#FBEDEA"
PALE_YELLOW = "#FBF4DF"
PALE_GREEN = "#EAF3EE"

FONT_REGULAR = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/Menlo.ttc"


if Path("C:/Windows/Fonts/arial.ttf").exists():
    FONT_REGULAR = "C:/Windows/Fonts/arial.ttf"
    FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"
    FONT_MONO = "C:/Windows/Fonts/consola.ttf"
elif Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists():
    FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(size: int, *, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO if mono else FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(path, size=size)


def canvas(title: str, subtitle: str = "") -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (W, H), IVORY)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((38, 34, W - 38, H - 34), radius=28, fill=PAPER, outline=LINE, width=3)
    draw.text((86, 66), title, font=font(44, bold=True), fill=BROWN)
    if subtitle:
        draw.text((88, 124), subtitle, font=font(24), fill=MUTED)
    draw.line((86, 174, W - 86, 174), fill=LINE, width=3)
    return image, draw


def save(image: Image.Image, name: str) -> None:
    image.save(ASSETS / name, dpi=(220, 220), optimize=True)


def centered(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    size: int,
    *,
    fill: str = INK,
    bold: bool = False,
) -> None:
    x1, y1, x2, y2 = box
    # Keep explicit rows in examples. Measure labels in the selected typeface.
    while True:
        f = font(size, bold=bold)
        wrapped = []
        for row in text.splitlines():
            if draw.textlength(row, font=f) <= x2 - x1:
                wrapped.append(row)
            else:
                wrapped.extend(
                    textwrap.wrap(
                        row, width=max(8, int((x2 - x1) / (size * 0.57))), break_long_words=False
                    )
                )
        if len(wrapped) * size * 1.25 <= y2 - y1 and all(
            draw.textlength(line, font=f) <= x2 - x1 for line in wrapped
        ):
            break
        size -= 1
        if size < 14:
            raise ValueError(f"Label does not fit: {text}")
    line_h = size * 1.25
    total_h = len(wrapped) * line_h
    y = (y1 + y2 - total_h) / 2
    for line in wrapped:
        bbox = draw.textbbox((0, 0), line, font=f)
        draw.text(((x1 + x2 - (bbox[2] - bbox[0])) / 2, y), line, font=f, fill=fill)
        y += line_h


def card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    body: str,
    *,
    accent: str = BLUE,
    fill: str = PAPER,
) -> None:
    draw.rounded_rectangle(box, radius=24, fill=fill, outline=accent, width=4)
    x1, y1, x2, _ = box
    draw.rounded_rectangle((x1, y1, x2, y1 + 62), radius=22, fill=accent)
    draw.rectangle((x1, y1 + 38, x2, y1 + 62), fill=accent)
    centered(draw, (x1 + 16, y1 + 4, x2 - 16, y1 + 59), title, 26, fill=PAPER, bold=True)
    centered(draw, (x1 + 28, y1 + 76, x2 - 28, box[3] - 18), body, 22, fill=INK)


def arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    *,
    colour: str = BROWN,
    width: int = 6,
) -> None:
    draw.line((*start, *end), fill=colour, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 20
    for offset in (2.55, -2.55):
        point = (
            end[0] + length * math.cos(angle + offset),
            end[1] + length * math.sin(angle + offset),
        )
        draw.line((*end, *point), fill=colour, width=width)


def architecture() -> None:
    image, draw = canvas(
        "CLI-centred system architecture", "One canonical rules engine, two delivery interfaces"
    )
    card(
        draw,
        (95, 260, 445, 500),
        "Player",
        "keyboard input\nterminal feedback",
        accent=CORAL,
        fill=PALE_CORAL,
    )
    card(
        draw,
        (545, 230, 975, 530),
        "mastermind_cli",
        "offline core + CSV\nonline HTTP + WebSocket\nkeyboard menus",
        accent=BROWN,
    )
    card(
        draw,
        (1090, 230, 1705, 530),
        "mastermind_core",
        "models | presets | validation\nfeedback | engine | scoring",
        accent=BLUE,
        fill=PALE_BLUE,
    )
    card(
        draw,
        (545, 675, 975, 930),
        "CSVScoreStore",
        "UTF-8 scores\nsafe append + sorted read\natomic export",
        accent=GREEN,
        fill=PALE_GREEN,
    )
    card(
        draw,
        (1090, 675, 1705, 930),
        "FastAPI product",
        "same rules + account data\nauth, MongoDB, Redis",
        accent=YELLOW,
        fill=PALE_YELLOW,
    )
    arrow(draw, (445, 380), (545, 380))
    arrow(draw, (975, 380), (1090, 380))
    arrow(draw, (755, 530), (755, 675))
    arrow(draw, (1395, 675), (1395, 530))
    arrow(draw, (975, 500), (1090, 675), colour=CORAL)
    draw.text((1010, 570), "online", font=font(22), fill=CORAL)
    save(image, "architecture.png")


def cli_flow() -> None:
    image, draw = canvas(
        "Program control flow",
        "Without --online the launcher shows eight choices. The --online flag opens the service menu directly.",
    )
    nodes = [
        ((680, 215, 1120, 315), "Start / parse arguments", BLUE),
        ((580, 370, 1220, 490), "Local menu", BROWN),
        ((90, 620, 500, 810), "1 Play / 8 Daily", CORAL),
        ((580, 620, 990, 810), "2 Scores / 7 History", GREEN),
        ((1070, 620, 1690, 810), "3 Rules / 4 Export / 6 Online", BLUE),
    ]
    for box, text, colour in nodes:
        draw.rounded_rectangle(box, radius=24, fill=PAPER, outline=colour, width=5)
        centered(draw, box, text, 27, bold=True)
    arrow(draw, (900, 315), (900, 370))
    for target_x in (295, 785, 1380):
        arrow(draw, (900, 490), (target_x, 620), colour=MUTED, width=4)
    draw.text(
        (150, 900),
        "5 exits local play. Online menus use 0 to go back. Invalid numbers prompt a retry.",
        font=font(28),
        fill=MUTED,
    )
    save(image, "cli_flow.png")


def ipo_cycle() -> None:
    image, draw = canvas(
        "Input-Process-Output cycle",
        "Every accepted attempt follows the same deterministic pipeline",
    )
    items = [
        (
            (90, 300, 530, 820),
            "INPUT",
            "Player name\nDifficulty/custom settings\nHuman secret if needed\nGuess or quit",
            CORAL,
            PALE_CORAL,
        ),
        (
            (680, 300, 1120, 820),
            "PROCESS",
            "Normalize tokens\nValidate invariants\nCalculate duplicate-safe feedback\nTransition state\nCalculate terminal score",
            BLUE,
            PALE_BLUE,
        ),
        (
            (1270, 300, 1710, 820),
            "OUTPUT",
            "Attempt history\nBlack/white pegs\nAttempts remaining\nResult + score\nCSV record/export",
            GREEN,
            PALE_GREEN,
        ),
    ]
    for box, title, body, accent, fill in items:
        card(draw, box, title, body, accent=accent, fill=fill)
    arrow(draw, (530, 560), (680, 560))
    arrow(draw, (1120, 560), (1270, 560))
    save(image, "ipo_cycle.png")


def state_machine() -> None:
    image, draw = canvas(
        "Game state transition model", "Terminal states cannot accept another guess"
    )
    states = {
        "created": (170, 500, BLUE),
        "active": (650, 500, CORAL),
        "won": (1240, 270, GREEN),
        "lost": (1470, 445, RED),
        "abandoned": (1240, 650, BROWN),
        "expired": (770, 790, YELLOW),
    }
    for label, (x, y, colour) in states.items():
        draw.ellipse((x - 115, y - 62, x + 115, y + 62), fill=PAPER, outline=colour, width=6)
        centered(draw, (x - 110, y - 55, x + 110, y + 55), label.upper(), 25, bold=True)
    arrow(draw, (285, 500), (535, 500))
    arrow(draw, (765, 470), (1125, 295), colour=GREEN)
    arrow(draw, (765, 500), (1355, 455), colour=RED)
    arrow(draw, (750, 550), (1125, 650), colour=BROWN)
    arrow(draw, (690, 560), (780, 730), colour=YELLOW)
    draw.text((350, 450), "create_game", font=font(22), fill=MUTED)
    draw.text((900, 330), "all black", font=font(22), fill=MUTED)
    draw.text((1040, 470), "last miss", font=font(22), fill=MUTED)
    draw.text((900, 610), "quit", font=font(22), fill=MUTED)
    save(image, "state_machine.png")


def feedback_walkthrough() -> None:
    image, draw = canvas(
        "Duplicate-safe feedback worked example", "Secret R B R G and guess R R B Y"
    )
    colours = {"R": CORAL, "B": BLUE, "G": GREEN, "Y": YELLOW}
    labels = [("SECRET", ["R", "B", "R", "G"], 280), ("GUESS", ["R", "R", "B", "Y"], 440)]
    for label, pegs, y in labels:
        draw.text((160, y + 28), label, font=font(28, bold=True), fill=BROWN)
        for index, peg in enumerate(pegs):
            x = 470 + index * 240
            draw.ellipse((x, y, x + 110, y + 110), fill=colours[peg], outline=BROWN, width=4)
            centered(draw, (x, y, x + 110, y + 110), peg, 34, fill=PAPER, bold=True)
    draw.rounded_rectangle((190, 640, 780, 910), radius=26, fill=PALE_GREEN, outline=GREEN, width=4)
    centered(
        draw,
        (220, 655, 750, 895),
        "1. Remove exact position 1\nBLACK = 1\nUnmatched secret: B R G\nUnmatched guess: R B Y",
        27,
    )
    draw.rounded_rectangle((1010, 640, 1610, 910), radius=26, fill=PALE_BLUE, outline=BLUE, width=4)
    centered(
        draw,
        (1040, 655, 1580, 895),
        "2. Intersect remaining counts\nR = 1, B = 1\nWHITE = 2\nFinal feedback: 1 black, 2 white",
        27,
    )
    arrow(draw, (790, 775), (1000, 775), colour=BROWN)
    save(image, "feedback_walkthrough.png")


def data_model() -> None:
    image, draw = canvas(
        "CLI data model", "Frozen game values separate domain state from file records"
    )
    boxes = [
        (
            (80, 240, 500, 475),
            "GameConfig",
            "colours\ncode_length\nmax_attempts\nduplicates_allowed",
            BLUE,
        ),
        (
            (690, 220, 1110, 500),
            "GameState",
            "mode | status\nattempts tuple\nstarted/completed\nscore",
            CORAL,
        ),
        ((1300, 240, 1720, 475), "AttemptRecord", "number | guess\nFeedback\nsubmitted_at", GREEN),
        (
            (690, 690, 1110, 945),
            "ScoreRecord",
            "player + settings\nattempts + score\nversion + result",
            YELLOW,
        ),
        ((1300, 690, 1720, 945), "CSV row", "13 stable fields\nUTF-8\nno secret code", BROWN),
    ]
    for box, title, body, accent in boxes:
        card(draw, box, title, body, accent=accent)
    arrow(draw, (500, 360), (690, 360))
    arrow(draw, (1110, 360), (1300, 360))
    arrow(draw, (900, 500), (900, 690))
    arrow(draw, (1110, 815), (1300, 815))
    save(image, "data_model.png")


def validation_flow() -> None:
    image, draw = canvas(
        "Guess validation decision flow",
        "At the guess prompt, quit abandons the match before validation. Other invalid input costs no turn.",
    )
    steps = [
        ("Raw input", 165, BLUE),
        ("Nonempty?", 410, YELLOW),
        ("Separators valid?", 655, YELLOW),
        ("Correct length?", 900, YELLOW),
        ("Known colours?", 1145, YELLOW),
        ("Repeat rule met?", 1390, YELLOW),
        ("Accepted tuple", 1635, GREEN),
    ]
    y = 440
    for label, x, colour in steps:
        box = (x - 95, y - 70, x + 95, y + 70)
        draw.rounded_rectangle(box, radius=20, fill=PAPER, outline=colour, width=5)
        centered(draw, box, label, 21, bold=True)
    for (_, x1, _), (_, x2, _) in pairwise(steps):
        arrow(draw, (x1 + 95, y), (x2 - 95, y), colour=MUTED, width=4)
    draw.rounded_rectangle((525, 700, 1275, 890), radius=24, fill=PALE_CORAL, outline=RED, width=4)
    centered(
        draw,
        (560, 720, 1240, 870),
        "Failure raises a DomainError with a code and message\nCLI displays the message, keeps the state active, and asks again",
        27,
    )
    for _, x, _ in steps[1:-1]:
        arrow(draw, (x, 510), (900, 700), colour=RED, width=3)
    save(image, "validation_flow.png")


def csv_pipeline() -> None:
    image, draw = canvas(
        "CSV persistence and export pipeline",
        "Safety checks protect availability, data integrity, and spreadsheet users",
    )
    items = [
        (
            (80, 300, 385, 760),
            "Terminal result",
            "ScoreRecord.now\n13 explicit fields\nsecret excluded",
            CORAL,
        ),
        (
            (460, 300, 765, 760),
            "Sanitize",
            "csv_safe prefixes\nformula-like values\nUTF-8 + newline=''",
            YELLOW,
        ),
        ((825, 300, 1102, 760), "Persist", "create directory\nheader once\nflush + fsync", GREEN),
        (
            (1150, 300, 1432, 760),
            "Read/sort",
            "score descending\nattempts ascending\ntimestamp ascending",
            BLUE,
        ),
        ((1480, 300, 1740, 760), "Export", "temporary file\nos.replace", BROWN),
    ]
    for box, title, body, colour in items:
        card(draw, box, title, body, accent=colour)
    for a, b in pairwise(items):
        arrow(draw, (a[0][2], 530), (b[0][0], 530), colour=MUTED, width=4)
    save(image, "csv_pipeline.png")


def horizontal_bars(
    name: str,
    title: str,
    subtitle: str,
    rows: list[tuple[str, float, str]],
    maximum: float,
    suffix: str = "",
) -> None:
    image, draw = canvas(title, subtitle)
    left, right = 420, 1640
    y = 250
    for label, value, colour in rows:
        draw.text((105, y + 16), label, font=font(27, bold=True), fill=INK)
        draw.rounded_rectangle((left, y, right, y + 65), radius=20, fill="#EEE8E1")
        end = left + int((right - left) * value / maximum)
        draw.rounded_rectangle((left, y, end, y + 65), radius=20, fill=colour)
        draw.text((end + 18, y + 15), f"{value:g}{suffix}", font=font(26, bold=True), fill=BROWN)
        y += 140
    save(image, name)


def charts() -> None:
    evidence = json.loads((Path(__file__).resolve().parent / "verification.json").read_text())
    horizontal_bars(
        "presets_chart.png",
        "Official difficulty presets",
        "Code length and palette size rise while attempts become more constrained",
        [
            ("Easy - attempts", 12, GREEN),
            ("Normal - attempts", 10, BLUE),
            ("Hard - attempts", 8, CORAL),
            ("Expert - attempts", 8, BROWN),
        ],
        12,
    )
    horizontal_bars(
        "coverage_chart.png",
        "Measured branch-aware coverage",
        "Windows subset of 103 tests, including branches. Live service tests excluded.",
        [
            ("Core engine", evidence["core_coverage_percent"], GREEN),
            (
                "CSV storage",
                evidence["module_coverage_percent"]["apps/cli/mastermind_cli/storage.py"],
                BLUE,
            ),
            (
                "Online transport",
                evidence["module_coverage_percent"]["apps/cli/mastermind_cli/online_client.py"],
                YELLOW,
            ),
            (
                "Online menus",
                evidence["module_coverage_percent"]["apps/cli/mastermind_cli/online.py"],
                CORAL,
            ),
        ],
        100,
        "%",
    )
    image, draw = canvas(
        "Verification evidence",
        f"{evidence['date']}   /   Linux CI with MongoDB and Redis, plus a separate Windows run",
    )
    metrics = [
        ("Python suite", f"{evidence['tests']} passed", GREEN),
        ("CLI cases", f"{evidence['tests_by_area']['cli']} passed", BLUE),
        ("API cases", f"{evidence['tests_by_area']['api']} passed", YELLOW),
        ("Core coverage", f"{evidence['core_coverage_percent']}%", BLUE),
        ("Windows core + CLI", f"{evidence['combined_coverage_percent']}%", CORAL),
        ("Ruff + mypy", "passed", GREEN),
    ]
    for index, (label, value, colour) in enumerate(metrics):
        col, row = index % 3, index // 3
        x1, y1 = 105 + col * 555, 260 + row * 345
        box = (x1, y1, x1 + 480, y1 + 260)
        draw.rounded_rectangle(box, radius=28, fill=PAPER, outline=colour, width=5)
        centered(draw, (x1 + 20, y1 + 35, x1 + 460, y1 + 135), value, 43, fill=colour, bold=True)
        centered(draw, (x1 + 20, y1 + 145, x1 + 460, y1 + 230), label, 27, fill=INK)
    save(image, "test_results.png")
    image, draw = canvas("score_v1 composition", "Example: Normal difficulty won in four attempts")
    parts = [
        ("Attempts", 700, CORAL),
        ("Code length", 200, BLUE),
        ("Palette", 120, GREEN),
        ("Duplicates", 100, YELLOW),
    ]
    total = sum(value for _, value, _ in parts)
    x = 160
    for label, value, colour in parts:
        width = int(1480 * value / total)
        draw.rectangle((x, 360, x + width, 590), fill=colour)
        centered(draw, (x + 8, 375, x + width - 8, 505), str(value), 34, fill=PAPER, bold=True)
        centered(draw, (x + 8, 505, x + width - 8, 580), label, 20, fill=PAPER, bold=True)
        x += width
    centered(
        draw,
        (300, 690, 1500, 900),
        "(10 - 4 + 1) x 100 + 4 x 50 + 6 x 20 + 100 = 1,120 points",
        34,
        bold=True,
    )
    save(image, "scoring_chart.png")


def gantt() -> None:
    image, draw = canvas(
        "Project Gantt chart", "Indicative plan over twelve weeks, with overlapping phases"
    )
    tasks = [
        ("Problem definition", 1, 2, CORAL),
        ("Analysis + constraints", 2, 3, YELLOW),
        ("Core design", 3, 5, BLUE),
        ("CLI implementation", 5, 7, BROWN),
        ("CSV persistence", 6, 8, GREEN),
        ("Unit + integration tests", 7, 10, CORAL),
        ("Debugging + hardening", 9, 11, YELLOW),
        ("Documentation + evaluation", 10, 12, BLUE),
    ]
    left, top = 500, 250
    cell = 95
    for week in range(1, 13):
        x = left + (week - 1) * cell
        centered(draw, (x, 205, x + cell, 250), f"W{week}", 20, bold=True)
        draw.line((x, top, x, 930), fill=LINE, width=2)
    draw.line((left + 12 * cell, top, left + 12 * cell, 930), fill=LINE, width=2)
    for row, (label, start, end, colour) in enumerate(tasks):
        y = top + row * 82
        draw.text((90, y + 18), label, font=font(23, bold=True), fill=INK)
        draw.rounded_rectangle(
            (left + (start - 1) * cell + 5, y + 8, left + end * cell - 5, y + 60),
            radius=18,
            fill=colour,
        )
    save(image, "gantt_chart.png")


def module_graph() -> None:
    image, draw = canvas(
        "Module relationship graph",
        "The CLI depends inward on pure rules; persistence remains at the edge",
    )
    nodes = {
        "app.py": (300, 300, CORAL),
        "online.py": (300, 560, CORAL),
        "online_client.py": (300, 850, BLUE),
        "terminal.py": (750, 300, YELLOW),
        "storage.py": (750, 560, GREEN),
        "API + realtime": (750, 850, BLUE),
        "engine.py": (1200, 560, BROWN),
        "presets.py": (1200, 300, BLUE),
        "models.py": (1560, 300, BLUE),
        "feedback.py": (1560, 560, CORAL),
        "scoring.py": (1560, 850, GREEN),
        "validation.py": (1200, 850, YELLOW),
    }
    edges = [
        ("app.py", "storage.py"),
        ("app.py", "terminal.py"),
        ("app.py", "presets.py"),
        ("app.py", "engine.py"),
        ("online.py", "terminal.py"),
        ("online.py", "online_client.py"),
        ("online_client.py", "API + realtime"),
        ("API + realtime", "engine.py"),
        ("engine.py", "models.py"),
        ("engine.py", "validation.py"),
        ("engine.py", "feedback.py"),
        ("engine.py", "scoring.py"),
        ("presets.py", "models.py"),
    ]
    for source, target in edges:
        sx, sy, _ = nodes[source]
        tx, ty, _ = nodes[target]
        arrow(draw, (sx, sy), (tx, ty), colour="#B7AAA0", width=4)
    for label, (x, y, colour) in nodes.items():
        box = (x - 145, y - 50, x + 145, y + 50)
        draw.rounded_rectangle(box, radius=22, fill=PAPER, outline=colour, width=4)
        centered(draw, box, label, 24, bold=True)
    draw.text(
        (115, 960),
        "localization.py translates offline prompts; online.py holds bilingual menu labels",
        font=font(25),
        fill=MUTED,
    )
    save(image, "module_graph.png")


def panel(name: str, title: str, lines: list[str]) -> None:
    image = Image.new("RGB", (1800, 168 + len(lines) * 47), "#152330")
    d = ImageDraw.Draw(image)
    d.text((58, 38), title, font=font(35, bold=True), fill="#FFFFFF")
    d.line((58, 102, 1742, 102), fill="#476277", width=2)
    for i, line in enumerate(lines):
        point = 34
        while d.textlength(line, font=font(point, mono=True)) > 1670:
            point -= 1
        tint = (
            "#FFDA91"
            if line.startswith(
                ("Guess", "Choose", "Without", "Input is", "Score:", "All matches", "Time bonus")
            )
            else "#F2F6FA"
        )
        d.text((60, 125 + i * 47), line, font=font(point, mono=True), fill=tint)
    save(image, name + ".png")


def code_and_terminal_assets() -> None:
    clips = json.loads((ASSETS.parent / "capture_extracts.json").read_text(encoding="utf8"))
    titles = {
        "terminal_menu": "Main menu and invalid choice",
        "terminal_game": "Two accepted turns",
        "board": "Scores and history",
        "recovery": "Correcting an impossible game",
        "daily": "Offline daily practice",
        "loss": "An unsuccessful last guess",
        "privacy": "Visible entry in a redirected session",
        "terminal_tests": "Selected command output",
    }
    for key, title in titles.items():
        panel(key, title, clips[key].strip().splitlines())
    core = ROOT / "packages/mastermind_core/mastermind_core"
    cli = ROOT / "apps/cli/mastermind_cli"
    for key, path, first, last in [
        ("code_feedback", core / "feedback.py", "black = 0", "return Feedback("),
        ("code_validation", core / "validation.py", "code = normalize_code(value)", "return code"),
        ("code_cli_menu", cli / "app.py", 'self.output("\\n1. Start game', "choice = self.input("),
        (
            "code_submit_guess",
            core / "engine.py",
            "attempts = (*state.attempts",
            "completed_at = timestamp",
        ),
        ("code_storage", cli / "storage.py", "def csv_safe", "return text"),
    ]:
        src = path.read_text(encoding="utf8").splitlines()
        a = next(i for i, s in enumerate(src) if s.strip().startswith(first))
        z = next(
            i
            for i, s in enumerate(src)
            if i > a
            and (s.strip() == last if key == "code_storage" else s.strip().startswith(last))
        )
        panel(
            key,
            f"{path.name}    /    lines {a + 1}-{z + 1}",
            [f"{i + 1:3}   {s}" for i, s in enumerate(src[a : z + 1], a)],
        )


def processes() -> None:
    flows = {
        "normalize": (
            "Normalising a guess",
            "Trim and check text input",
            "Compact letters?",
            "Split by character",
            "Split at valid separators",
            "Uppercase and validate",
            "Reject blanks, reserved input and malformed separators before splitting.",
        ),
        "matching": (
            "Matching a pair of pegs",
            "Read the next position",
            "Same colour here?",
            "Add one black peg",
            "Save both unmatched pegs",
            "Repeat for each position",
            "At the end, sum the smaller unmatched count for each colour.",
        ),
        "sorting": (
            "Constructing a leaderboard",
            "Sort the valid records",
            "Winning result?",
            "Select daily or ordinary",
            "Keep for history and export",
            "Print up to 20 per board",
            "Rank by score descending, attempts ascending, then the earliest timestamp.",
        ),
        "points": (
            "Awarding points",
            "Read the final game state",
            "Has the player won?",
            "Base score plus eligible bonus",
            "Award zero points",
            "Save the result and version",
            "Option 8 adds up to 60 points on a win. Other scores use the base calculation.",
        ),
        "random": (
            "Computer secret generation",
            "Read the validated configuration",
            "Repeats allowed?",
            "Choose once per position",
            "Sample distinct colours",
            "Return an ordered tuple",
            "Ordinary computer games use SystemRandom. Local daily practice follows a separate date-based path.",
        ),
        "export": (
            "Protecting an existing export",
            "Check path and read the source",
            "Can the file be read?",
            "Write, flush and sync a temp file",
            "Report the error and stop",
            "Replace only after success",
            "A failed write removes its temporary file. The original destination is left in place.",
        ),
    }
    for name, (title, top, condition, yes, no, finish, note) in flows.items():
        im, d = canvas(title, note)
        for box, txt, c in [
            ((410, 212, 1390, 314), top, BLUE),
            ((98, 624, 854, 745), yes, GREEN),
            ((946, 624, 1702, 745), no, CORAL),
            ((410, 864, 1390, 966), finish, BROWN),
        ]:
            d.rounded_rectangle(box, 18, fill=PAPER, outline=c, width=5)
            centered(d, box, txt, 33, bold=True)
        d.polygon(
            [(900, 367), (1330, 470), (900, 573), (470, 470)], fill=PALE_BLUE, outline=BLUE, width=4
        )
        centered(d, (552, 410, 1248, 530), condition, 31, bold=True)
        arrow(d, (900, 315), (900, 365))
        for x, start, txt in [(476, 470, "Yes"), (1324, 1330, "No")]:
            arrow(d, (start, 474), (x, 621))
            d.text((x + 25, 541), txt, fill=INK, font=font(29, bold=True))
            if x == 476 or name not in {"sorting", "export"}:
                arrow(d, (x, 746), (665 if x == 476 else 1135, 861))
        save(im, name + ".png")


def classes() -> None:
    im, d = canvas(
        "Class diagram",
        "Selected attributes and types. The CLI creates the stored record after a game ends.",
    )
    for x, y, title, attrs in [
        (
            65,
            226,
            "GameConfig",
            [
                "colours : tuple",
                "code_length : int",
                "max_attempts : int",
                "duplicates_allowed : bool",
            ],
        ),
        (
            675,
            226,
            "GameState",
            [
                "mode : GameMode",
                "status : GameStatus",
                "attempts : tuple",
                "transition() : GameState",
            ],
        ),
        (
            1285,
            226,
            "AttemptRecord",
            ["number : int", "guess : tuple", "feedback : Feedback", "submitted_at : datetime"],
        ),
        (
            65,
            700,
            "ScoreRecord",
            ["timestamp : str", "player_name : str", "score : int", "result : str"],
        ),
        (
            675,
            700,
            "ScoreBreakdown",
            ["attempts : int", "difficulty : int", "time : int", "total : int"],
        ),
        (1285, 700, "Feedback", ["black : int", "white : int"]),
    ]:
        d.rectangle((x, y, x + 450, y + 280), fill=PAPER, outline=BROWN, width=3)
        d.rectangle((x, y, x + 450, y + 62), fill=BROWN)
        d.text((x + 20, y + 10), title, fill=PAPER, font=font(32, bold=True))
        for i, s in enumerate(attrs):
            d.text((x + 17, y + 80 + i * 47), s, fill=INK, font=font(27, mono=True))
    for start, end, label, at in [
        ((674, 355), (517, 355), "1", (580, 307)),
        ((1126, 355), (1283, 355), "0..20", (1165, 307)),
        ((1510, 508), (1510, 699), "1", (1530, 579)),
        ((900, 508), (900, 699), "0..1", (922, 579)),
        ((722, 508), (362, 699), "CLI saves", (383, 546)),
    ]:
        arrow(d, start, end)
        d.text(at, label, fill=BROWN, font=font(29, bold=True))
    save(im, "classes.png")


def main() -> None:
    architecture()
    cli_flow()
    ipo_cycle()
    state_machine()
    feedback_walkthrough()
    data_model()
    validation_flow()
    csv_pipeline()
    charts()
    gantt()
    module_graph()
    code_and_terminal_assets()
    processes()
    classes()
    manifest = {path.name: path.stat().st_size for path in sorted(ASSETS.glob("*.png"))}
    (ASSETS / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated {len(manifest)} report figures in {ASSETS}")


if __name__ == "__main__":
    main()
