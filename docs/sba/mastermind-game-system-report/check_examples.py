"""Recheck the numerical examples in the v1.2.0 report using the application code."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from mastermind_cli.storage import CSV_FIELDS, CSVScoreStore, ScoreRecord
from mastermind_core import (
    COLOUR_IDS,
    CodeMakerType,
    DomainError,
    GameConfig,
    GameMode,
    GameStatus,
    calculate_feedback,
    calculate_local_daily_score,
    calculate_score,
    create_game,
    get_preset,
    normalize_code,
    submit_guess,
    validate_code,
)

HERE = Path(__file__).resolve().parent


def rows(number: int) -> list[list[str]]:
    source = (HERE / "report_source.md").read_text(encoding="utf8")
    table = source.split(f"**Table {number}. ", 1)[1].split("**", 1)[1].strip().split("\n\n", 1)[0]
    return [
        [cell.strip().strip("\x60") for cell in line.strip("|").split("|")]
        for line in table.splitlines()[2:]
    ]


def check_rules() -> None:
    for preset, n, length, limit, repeats, ranked in rows(11):
        cfg = get_preset(preset)
        assert (
            len(cfg.colours),
            cfg.code_length,
            cfg.max_attempts,
            cfg.duplicates_allowed,
            cfg.ranked,
        ) == (int(n), int(length), int(limit), repeats == "Yes", ranked == "Yes")
    assert tuple(name for name, _, _ in rows(14)) == CSV_FIELDS
    assert (
        normalize_code("  r, b-g y  ")
        == validate_code("rbgy", get_preset("normal"))
        == tuple("RBGY")
    )
    for raw, reason in [
        ("R,B,,Y", "MALFORMED_GUESS"),
        ("RBG", "INVALID_GUESS_LENGTH"),
        ("RBGK", "UNKNOWN_COLOUR"),
        ("RRGY", "DUPLICATES_NOT_ALLOWED"),
    ]:
        try:
            validate_code(raw, get_preset("easy"))
        except DomainError as exc:
            assert exc.code == reason
        else:
            raise AssertionError(raw)
    for secret, guess, counts in [
        ("RRGB", "RBRR", (1, 2)),
        ("RBRG", "RRBY", (1, 2)),
        ("RBYW", "RBGY", (2, 1)),
    ]:
        value = calculate_feedback(tuple(secret), tuple(guess))
        assert (value.black, value.white) == counts
    cfg = GameConfig(COLOUR_IDS[:5], 3, 2, True, code_maker=CodeMakerType.HUMAN)
    state = create_game(cfg, GameMode.PASS_AND_PLAY)
    for guess in ("RRR", "RBG"):
        state = submit_guess(state, tuple("RBG"), guess)
    assert state.status is GameStatus.WON and state.score and state.score.total == 450
    cases = rows(38)[1:]
    for settings, row in zip(
        [
            ("RBGY", 4, 10, False),
            ("RBGYR", 4, 10, False),
            ("RBGYW", 7, 10, True),
            ("RBGYW", 4, 21, True),
            ("RBGYW", 6, 10, False),
        ],
        cases,
        strict=True,
    ):
        try:
            GameConfig(tuple(settings[0]), *settings[1:])
        except DomainError as exc:
            assert exc.code == row[2]
        else:
            raise AssertionError(row)


def check_scores() -> None:
    for desc, a, d, total in rows(29)[:-1]:
        name, turn = desc.split(" on turn ")
        score = calculate_score(
            get_preset(name), status=GameStatus.WON, attempts_used=int(turn), elapsed_seconds=12
        )
        assert [score.attempts, score.difficulty, score.total] == [
            int(x.replace(",", "")) for x in (a, d, total)
        ]
    started = datetime(2026, 12, 30, tzinfo=UTC)
    cfg = replace(get_preset("normal"), ranked=False, time_bonus_cap=60)
    for seconds, bonus in [(0.9, 60), (12, 48), (12.8, 48), (59, 1), (60, 0), (61, 0)]:
        game = create_game(cfg, GameMode.DAILY, at=started)
        for guess in ("RRRR", "BBBB", "RBGY"):
            game = submit_guess(game, tuple("RBGY"), guess, at=started + timedelta(seconds=seconds))
        assert game.score and game.score.total == 1220 and game.score.time == 0
        local = calculate_local_daily_score(game)
        assert (
            local.total == 1220 + bonus
            and local.time == bonus
            and local.version == "local_daily_v1"
        )


def check_ranking() -> None:
    with TemporaryDirectory() as directory:
        store = CSVScoreStore(Path(directory) / "scores.csv")
        for name, status, key, _, _ in rows(22):
            negative, turns, clock = key.strip("()").replace("\u2212", "-").split(", ")
            limit = {"Ada": 9, "Bo": 8, "Chi": 8, "Di": 10, "Eva": 10, "Fan": 6}[name]
            cfg = GameConfig(COLOUR_IDS[:5], 4, limit, False)
            score = calculate_score(
                cfg, status=GameStatus(status), attempts_used=int(turns), elapsed_seconds=0
            )
            assert score.total == -int(negative)
            store.append(
                ScoreRecord(
                    f"2026-12-30T{clock}:00+00:00",
                    name,
                    "solo",
                    "custom",
                    "computer",
                    5,
                    4,
                    False,
                    int(turns),
                    limit,
                    score.total,
                    score.version,
                    status,
                )
            )
        records = store.read()
        ranked = [r.player_name for r in records if r.result == "won"]
        assert ranked == ["Chi", "Bo", "Ada", "Fan"]
        for name, _, _, position, rank in rows(22):
            assert records[int(position) - 1].player_name == name
            assert rank == (str(ranked.index(name) + 1) if name in ranked else "—")
        assert f"{len(ranked) / len(records):.1%}" == "66.7%"


if __name__ == "__main__":
    check_rules()
    check_scores()
    check_ranking()
    print("Report examples agree with the game rules, scoring and CSV reader.")
