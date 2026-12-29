from __future__ import annotations

import warnings
from getpass import GetPassWarning
from pathlib import Path

import pytest
from mastermind_cli import CSVScoreStore, MastermindCLI
from mastermind_cli import __main__ as cli_main
from mastermind_cli.terminal import RESET, format_code, supports_colour


class FakeTerminal:
    def __init__(self, interactive: bool) -> None:
        self.interactive = interactive

    def isatty(self) -> bool:
        return self.interactive


class ScriptedIO:
    def __init__(self, values: list[str]) -> None:
        self.values = iter(values)
        self.output: list[str] = []

    def input(self, _prompt: str) -> str:
        return next(self.values)

    def print(self, value: str) -> None:
        self.output.append(value)


def test_terminal_colour_capability_respects_accessibility_and_stream_state() -> None:
    assert supports_colour(FakeTerminal(True), {}) is True
    assert supports_colour(FakeTerminal(False), {}) is False
    assert supports_colour(FakeTerminal(True), {"NO_COLOR": "1"}) is False
    assert supports_colour(FakeTerminal(True), {"TERM": "dumb"}) is False
    assert supports_colour(FakeTerminal(False), {"FORCE_COLOR": "1"}) is True


def test_colour_formatter_styles_each_identifier_without_changing_plain_fallback() -> None:
    identifiers = ("R", "B", "G", "Y", "W", "K", "O", "P", "C", "M")
    styled = format_code(identifiers, enabled=True)

    assert format_code(identifiers, enabled=False) == "R B G Y W K O P C M"
    assert styled.count(RESET) == len(identifiers)
    assert "\x1b[91mR\x1b[0m" in styled
    assert "\x1b[30;47mW\x1b[0m" in styled


def test_coloured_game_output_styles_palette_and_history_but_preserves_alignment(
    tmp_path: Path,
) -> None:
    io = ScriptedIO(["Ada", "5", "5", "3", "1", "y", "y", "RBG"])
    app = MastermindCLI(
        input_fn=io.input,
        secret_input_fn=lambda _prompt: "RBG",
        output_fn=io.print,
        colour_output=True,
        store=CSVScoreStore(tmp_path / "scores.csv"),
    )

    app.play_game()

    palette = next(line for line in io.output if line.startswith("Available colours:"))
    history = next(line for line in io.output if line.lstrip().startswith("1  \x1b"))
    assert "\x1b[91mR\x1b[0m" in palette
    assert "\x1b[94mB\x1b[0m" in palette
    assert "\x1b[92mG\x1b[0m" in history
    assert history.endswith("      3      0  ●●●")


def test_menu_handles_invalid_and_exit(tmp_path: Path) -> None:
    io = ScriptedIO(["nope", "5"])
    app = MastermindCLI(
        input_fn=io.input,
        output_fn=io.print,
        store=CSVScoreStore(tmp_path / "scores.csv"),
    )
    assert app.run() == 0
    assert "Enter a number from 1 to 8." in io.output


def test_abandoned_game_is_saved_with_zero_score(tmp_path: Path) -> None:
    io = ScriptedIO(["Player", "2", "quit"])
    store = CSVScoreStore(tmp_path / "scores.csv")
    app = MastermindCLI(input_fn=io.input, output_fn=io.print, store=store)
    app.play_game()
    saved = store.read()
    assert len(saved) == 1
    assert saved[0].result == "abandoned"
    assert saved[0].score == 0


def test_human_secret_is_obscured_and_each_valid_guess_shows_full_history(
    tmp_path: Path,
) -> None:
    io = ScriptedIO(["Ada", "5", "5", "3", "2", "y", "y", "RRR", "RBG"])
    secret_prompts: list[str] = []

    def secret_input(prompt: str) -> str:
        secret_prompts.append(prompt)
        return "RBG"

    app = MastermindCLI(
        input_fn=io.input,
        secret_input_fn=secret_input,
        output_fn=io.print,
        store=CSVScoreStore(tmp_path / "scores.csv"),
    )

    app.play_game()

    assert secret_prompts == ["Code Maker, enter the secret (input hidden): "]
    assert io.output.count("Attempt  Guess               Black  White  Feedback") == 2
    assert sum(line.lstrip().startswith("1  R R R") for line in io.output) == 2
    assert sum(line.lstrip().startswith("2  R B G") for line in io.output) == 1
    assert "1 attempt remaining." in io.output
    assert "0 attempts remaining." in io.output


def test_save_failure_warns_without_ending_game(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    io = ScriptedIO(["Ada", "2", "quit"])
    store = CSVScoreStore(tmp_path / "scores.csv")

    def fail_save(_record: object) -> None:
        raise OSError("disk unavailable")

    monkeypatch.setattr(store, "append", fail_save)
    app = MastermindCLI(input_fn=io.input, output_fn=io.print, store=store)

    app.play_game()

    assert "Warning: the result could not be saved (disk unavailable)." in io.output


def test_export_failure_warns_and_returns_to_caller(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    io = ScriptedIO(["copy.csv"])
    store = CSVScoreStore(tmp_path / "scores.csv")

    def fail_export(_destination: object) -> Path:
        raise OSError("read-only destination")

    monkeypatch.setattr(store, "export", fail_export)
    app = MastermindCLI(input_fn=io.input, output_fn=io.print, store=store)

    app.export_scores()

    assert "Warning: scores could not be exported (read-only destination)." in io.output


@pytest.mark.parametrize("exception", [EOFError(), KeyboardInterrupt()])
def test_main_handles_interrupted_input_safely(
    exception: BaseException,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def interrupt(_app: MastermindCLI) -> int:
        raise exception

    monkeypatch.setattr(MastermindCLI, "run", interrupt)

    assert cli_main.main([]) == 0
    assert "Session ended safely." in capsys.readouterr().out


def test_custom_retries_only_length_and_warns_before_visible_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdin", FakeTerminal(False))
    io = ScriptedIO(["Ada", "5", "5", "6", "10", "n", "6", "4", "y", "RBGY", "RBYW", "RBGY"])
    store = CSVScoreStore(tmp_path / "scores.csv")
    app = MastermindCLI(input_fn=io.input, output_fn=io.print, store=store)
    app.play_game()
    (row,) = store.read()
    assert (row.player_name, row.code_length, row.maximum_attempts) == ("Ada", 4, 10)
    assert row.result == "won" and row.attempts_used == 2
    assert any("Input is visible" in line for line in io.output)
    assert any("R Red | B Blue" in line for line in io.output)
    assert any("●● ○" in line for line in io.output)


def test_local_daily_challenge_saves_separate_wins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("mastermind_cli.app.derive_daily_secret", lambda *_: tuple("RBGY"))
    io = ScriptedIO(["8", "Ada", "RBGY", "2", "7", "5"])
    store = CSVScoreStore(tmp_path / "scores.csv")
    MastermindCLI(input_fn=io.input, output_fn=io.print, store=store).run()
    (row,) = store.read()
    assert row.mode == "daily" and row.scoring_version == "local_daily_v1"
    assert 1420 <= row.score <= 1480
    assert "Local daily high scores" in io.output
    assert "Local high scores" not in io.output
    assert any("Win rate: 100.0%" in line for line in io.output)


def test_chinese_palette_and_history(tmp_path: Path) -> None:
    io = ScriptedIO(["1", "Ada", "4", "quit", "2", "7", "5"])
    app = MastermindCLI(
        input_fn=io.input,
        output_fn=io.print,
        store=CSVScoreStore(tmp_path / "scores.csv"),
        locale="zh-Hant",
    )
    app.run()
    assert any("K 黑" in line and "C 青 | M 洋紅" in line for line in io.output)
    assert "本機尚未有勝利紀錄。" in io.output
    assert any("勝率" in line and "0.0%" in line for line in io.output)


def test_hidden_input_failure_warns_before_reading_visible_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(_prompt: str) -> str:
        warnings.warn("No echo control", GetPassWarning, stacklevel=2)
        pytest.fail("getpass must stop before reading an echoed secret")

    def visible(prompt: str) -> str:
        assert "visible" in prompt and "scrollback" in messages[-1]
        return "RGB"

    messages: list[str] = []
    monkeypatch.setattr("sys.stdin", FakeTerminal(True))
    monkeypatch.setattr("mastermind_cli.app.getpass", unavailable)
    app = MastermindCLI(input_fn=visible, secret_input_fn=unavailable, output_fn=messages.append)
    assert app._read_secret() == "RGB"


@pytest.mark.parametrize("guess", ["quit", "WWW"])
def test_invalid_secret_stays_private_and_only_loss_reveals_answer(
    guess: str, tmp_path: Path
) -> None:
    io = ScriptedIO(["Ada", "5", "5", "3", "1", "y", "y", guess])
    entries = iter(["R private G", "RBG"])
    store = CSVScoreStore(tmp_path / "scores.csv")
    MastermindCLI(
        input_fn=io.input,
        secret_input_fn=lambda _: next(entries),
        output_fn=io.print,
        store=store,
    ).play_game()
    assert "Enter exactly 3 pegs from the colour list." in io.output
    assert "private" not in " ".join(io.output).lower()
    reveals = [line for line in io.output if "R B G" in line]
    assert reveals == ([] if guess == "quit" else ["No attempts remain. The code was R B G."])
    saved = store.path.read_text(encoding="utf-8")
    assert "private" not in saved.lower() and "RBG" not in saved
