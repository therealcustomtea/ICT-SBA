from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
from mastermind_cli import CSVScoreStore, MastermindCLI, ScoreRecord


def record(name: str, score: int, attempts: int = 3) -> ScoreRecord:
    return ScoreRecord(
        timestamp="2026-07-15T00:00:00+00:00",
        player_name=name,
        mode="solo",
        difficulty="normal",
        code_maker="computer",
        number_of_colours=6,
        code_length=4,
        duplicates_allowed=True,
        attempts_used=attempts,
        maximum_attempts=10,
        score=score,
        scoring_version="score_v1",
        result="won",
    )


def test_missing_file_and_header_append(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "data" / "high_scores.csv")
    assert store.read() == []
    store.append(record("Ada", 1200))
    assert store.read() == [record("Ada", 1200)]
    assert (
        store.path.read_text(encoding="utf-8").splitlines()[0].startswith("timestamp,player_name")
    )


def test_scores_sort_and_skip_malformed_rows(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record("Lower", 900))
    store.append(record("Best", 1200, 4))
    store.append(record("Best fewer", 1200, 2))
    with store.path.open("a", encoding="utf-8") as handle:
        handle.write("broken,row\n")
    with pytest.warns(RuntimeWarning, match="Skipped malformed score row"):
        records = store.read()
    assert [item.player_name for item in records] == ["Best fewer", "Best", "Lower"]


def test_csv_injection_prevention_and_export(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record('=HYPERLINK("bad")', 500))
    assert "'=HYPERLINK" in store.path.read_text(encoding="utf-8")
    destination = store.export(tmp_path / "exports" / "copy.csv")
    assert destination.exists()
    assert len(destination.read_text(encoding="utf-8").splitlines()) == 2


def test_malformed_header_and_unreadable_path_warn_instead_of_crashing(tmp_path: Path) -> None:
    malformed = CSVScoreStore(tmp_path / "malformed.csv")
    malformed.path.write_text("not,the,score,header\n", encoding="utf-8")
    with pytest.warns(RuntimeWarning, match="header is malformed"):
        assert malformed.read() == []

    directory = CSVScoreStore(tmp_path)
    with pytest.warns(RuntimeWarning, match="Could not read local scores"):
        assert directory.read() == []


@pytest.mark.parametrize("name", ["-Alex", "+Ada", "@Sam", "=A1", "'-Alex", "'Jo", "\tTab", "\rCR"])
def test_safe_name_round_trip(name: str, tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record(name, 500))
    assert store.read()[0].player_name == name
    target = store.export(tmp_path / "copy.csv")
    assert target.read_bytes() == store.path.read_bytes()
    assert CSVScoreStore(target).read()[0].player_name == name


def test_scores_filter_before_limit_and_history_includes_all_results(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record("Ada", 800))
    for index in range(20):
        store.append(
            replace(
                record("Quit", 0, 0),
                result="abandoned",
                timestamp=f"2026-08-{index + 1:02}T12:00:00+00:00",
            )
        )
    store.append(
        replace(record("Loss", 0, 10), result="lost", timestamp="2026-09-01T00:00:00+00:00")
    )
    output: list[str] = []
    app = MastermindCLI(store=store, output_fn=output.append)
    app.show_scores()
    assert len(output) == 3 and "Ada" in output[-1]
    output.clear()
    app.show_history()
    assert "Win rate: 4.5%" in output[0]
    assert len(output) == 22 and "Loss" in output[2] and "Quit" in output[3]
    assert len(CSVScoreStore(store.export(tmp_path / "copy.csv")).read()) == 22


def test_truncated_boolean_and_export_over_history(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record("Ada", 100))
    with store.path.open("a", encoding="utf8") as handle:
        handle.write("2026-10-10,Jo,solo,easy,computer,5,4\n")
    with pytest.warns(RuntimeWarning, match="Skipped malformed"):
        assert len(store.read()) == 1
    with pytest.raises(OSError, match="different file"):
        store.export(store.path)


def test_unreadable_source_keeps_existing_export(tmp_path: Path) -> None:
    target = tmp_path / "copy.csv"
    target.write_text("previous export", encoding="utf8")
    store = CSVScoreStore(tmp_path / "source.csv")
    store.path.write_bytes(b"\xff")
    with pytest.raises(UnicodeError):
        store.export(target)
    assert target.read_text(encoding="utf8") == "previous export"


def test_equal_score_and_attempts_use_earliest_timestamp(tmp_path: Path) -> None:
    store = CSVScoreStore(tmp_path / "scores.csv")
    store.append(record("Later", 900))
    store.append(replace(record("Earlier", 900), timestamp="2026-07-14T00:00:00+00:00"))
    assert [row.player_name for row in store.read()] == ["Earlier", "Later"]


def test_desktop_scores_survive_separate_sessions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "data" / "high_scores.csv"
    monkeypatch.setenv("MASTERMIND_SCORE_PATH", str(path))
    CSVScoreStore().append(record("Ada", 900))
    assert CSVScoreStore().read() == [record("Ada", 900)]
    assert CSVScoreStore(tmp_path / "custom.csv").read() == []
