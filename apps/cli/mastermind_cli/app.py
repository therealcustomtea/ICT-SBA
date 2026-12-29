from __future__ import annotations

import csv
import sys
import warnings
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from getpass import GetPassWarning, getpass
from pathlib import Path

from mastermind_core import (
    COLOUR_IDS,
    COLOUR_NAMES,
    CodeMakerType,
    DomainError,
    GameConfig,
    GameMode,
    GameState,
    GameStatus,
    abandon_game,
    calculate_local_daily_score,
    create_game,
    derive_daily_secret,
    generate_secret,
    get_preset,
    submit_guess,
    validate_code,
)

from .localization import translate_local
from .storage import CSVScoreStore, ScoreRecord
from .terminal import format_code, supports_colour

Input = Callable[[str], str]
Output = Callable[[str], None]

RULES = """Mastermind rules
The Code Maker chooses a hidden sequence of coloured pegs.
Enter colour identifiers separated by spaces, commas, or hyphens.
A black peg means the right colour is in the right position.
A white peg means the right colour is in a different position.
Each secret peg can contribute at most one feedback peg.
Type quit during a game to abandon it."""


class MastermindCLI:
    def __init__(
        self,
        *,
        input_fn: Input = input,
        secret_input_fn: Input = getpass,
        output_fn: Output = print,
        colour_output: bool | None = None,
        store: CSVScoreStore | None = None,
        online_fn: Callable[[], None] | None = None,
        locale: str = "en",
        theme: str = "system",
        peg_style: str = "symbols",
        sound: bool = False,
    ) -> None:
        self.input: Input = lambda prompt: input_fn(translate_local(prompt, locale))
        self.locale = locale
        self.secret_input = secret_input_fn
        self.filled, self.empty = "●", "○"
        if output_fn is print:
            try:
                "●○".encode(sys.stdout.encoding or "ascii")
            except UnicodeEncodeError:
                self.filled, self.empty = "*", "o"
        self.output: Output = lambda message: output_fn(translate_local(message, locale))
        self.colour_output = (
            supports_colour()
            if colour_output is None and output_fn is print
            else bool(colour_output)
        )
        self.store = store or CSVScoreStore()
        self.online = online_fn
        self.theme, self.peg_style, self.sound = theme, peg_style, sound

    def run(self) -> int:
        self.output("Mastermind Logic Lab")
        while True:
            self.output("\n1. Start game")
            self.output("2. View local high scores")
            self.output("3. View rules")
            self.output("4. Export scores")
            self.output("5. Exit")
            self.output("6. Online features (same account as the GUI)")
            self.output("7. Recent matches")
            self.output("8. Local daily challenge")
            choice = self.input("Choose an option: ").strip()
            if choice == "1":
                self.play_game()
            elif choice == "2":
                self.show_scores()
            elif choice == "3":
                self.output(RULES)
            elif choice == "4":
                self.export_scores()
            elif choice == "5":
                self.output("Thanks for playing.")
                return 0
            elif choice == "6":
                if self.online is not None:
                    self.online()
                else:
                    self.output("Use mastermind --online to connect to the API.")
            elif choice == "7":
                self.show_history()
            elif choice == "8":
                self.play_game(daily=True)
            else:
                self.output("Enter a number from 1 to 8.")

    def play_game(self, *, daily: bool = False) -> None:
        player_name = self.input("Player name: ").strip() or "Player"
        if daily:
            day = datetime.now(UTC).date()
            self.output(f"Local daily challenge | {day} UTC | Up to 60 bonus points")
            difficulty = "normal"
            config = replace(get_preset(difficulty), ranked=False, time_bonus_cap=60)
            # This public seed makes the offline puzzle repeatable across devices.
            secret = derive_daily_secret(day, config, b"Cipherboard offline practice puzzle v1")
            mode = GameMode.DAILY
        else:
            self.output("\n1. Easy  2. Normal  3. Hard  4. Expert  5. Custom")
            choice = self._number("Choose difficulty: ", 1, 5)
            difficulty = ("easy", "normal", "hard", "expert", "custom")[choice - 1]
            config = self.custom_config() if choice == 5 else get_preset(difficulty)
            mode = (
                GameMode.PASS_AND_PLAY
                if config.code_maker is CodeMakerType.HUMAN
                else GameMode.SOLO
            )
            if mode is GameMode.PASS_AND_PLAY:
                self._show_palette(config)
            secret = self._choose_secret(config)

        self._show_palette(config)
        self.output(f"{self.filled} Black = exact | {self.empty} White = wrong position")
        state = create_game(config, mode)
        while state.status is GameStatus.ACTIVE:
            raw = self.input(f"Guess ({state.attempts_remaining} remaining): ").strip()
            if raw.casefold() == "quit":
                state = abandon_game(state)
                break
            try:
                state = submit_guess(state, secret, raw)
            except DomainError as exc:
                self.output(exc.message)
                continue
            self._show_attempt_history(state)
            if self.sound:
                self.output("\a")

        if state.status is GameStatus.WON:
            self.output(f"Code broken in {state.attempts_used} attempt(s)!")
        elif state.status is GameStatus.LOST:
            # Only a finished loss can reveal the answer, using known palette labels.
            labels = {peg: self._format_code((peg,)) for peg in config.colours}
            answer = " ".join(labels[peg] for peg in secret)
            self.output(f"No attempts remain. The code was {answer}.")
        else:
            self.output("Game abandoned. No score was awarded.")
        breakdown = calculate_local_daily_score(state) if daily else state.score
        assert breakdown is not None
        if daily:
            self.output(f"Time bonus: {breakdown.time}")
        score = breakdown.total
        self.output(f"Score: {score}")
        try:
            self.store.append(
                ScoreRecord.now(
                    player_name=player_name,
                    mode=state.mode.value,
                    difficulty=difficulty,
                    code_maker=config.code_maker.value,
                    number_of_colours=len(config.colours),
                    code_length=config.code_length,
                    duplicates_allowed=config.duplicates_allowed,
                    attempts_used=state.attempts_used,
                    maximum_attempts=config.max_attempts,
                    score=score,
                    scoring_version=breakdown.version,
                    result=state.status.value,
                )
            )
        except (OSError, csv.Error, UnicodeError) as exc:
            self.output(f"Warning: the result could not be saved ({exc}).")

    def _show_palette(self, config: GameConfig) -> None:
        palette = " | ".join(
            f"{self._format_code((peg,))} {translate_local(COLOUR_NAMES[peg], self.locale)}"
            for peg in config.colours
        )
        self.output(
            f"Available colours: {palette} | "
            f"Code length: {config.code_length} | Attempts: {config.max_attempts}"
        )
        self.output("Duplicates allowed." if config.duplicates_allowed else "No duplicate colours.")

    def _format_code(self, code: Sequence[str]) -> str:
        return format_code(
            code,
            enabled=self.colour_output and self.peg_style != "highContrast",
            theme=self.theme,
            peg_style=self.peg_style,
        )

    def _show_attempt_history(self, state: GameState) -> None:
        column_width = 26 if self.peg_style in {"patterns", "highContrast"} else 18
        self.output(f"Attempt  {'Guess':<{column_width}}  Black  White  Feedback")
        for attempt in state.attempts:
            plain_guess = format_code(attempt.guess, enabled=False, peg_style=self.peg_style)
            coloured_guess = self._format_code(attempt.guess)
            guess_padding = " " * max(0, column_width - len(plain_guess))
            black, white = attempt.feedback.black, attempt.feedback.white
            symbols = f"{self.filled * black} {self.empty * white}".strip() or "-"
            self.output(
                f"{attempt.number:>7}  {coloured_guess}{guess_padding}  "
                f"{black:>5}  {white:>5}  {symbols}"
            )
        label = "attempt" if state.attempts_remaining == 1 else "attempts"
        self.output(f"{state.attempts_remaining} {label} remaining.")

    def custom_config(self) -> GameConfig:
        number_of_colours = self._number("Number of colours (5-10): ", 5, 10)
        code_length = self._number("Code length (3-6): ", 3, 6)
        attempts = self._number("Maximum attempts (1-20): ", 1, 20)
        duplicates = self._yes_no("Allow duplicate colours? (y/n): ")
        if not duplicates and code_length > number_of_colours:
            self.output("Without duplicates, the code cannot be longer than the palette.")
            code_length = self._number(
                f"Code length (3-{number_of_colours}): ", 3, number_of_colours
            )
        human = self._yes_no("Human Code Maker? (y/n): ")
        return GameConfig(
            colours=COLOUR_IDS[:number_of_colours],
            code_length=code_length,
            max_attempts=attempts,
            duplicates_allowed=duplicates,
            code_maker=CodeMakerType.HUMAN if human else CodeMakerType.COMPUTER,
            ranked=False,
        )

    def _read_secret(self) -> str:
        prompt = translate_local("Code Maker, enter the secret (input hidden): ", self.locale)
        if self.secret_input is not getpass:
            return self.secret_input(prompt)
        if getattr(sys.stdin, "isatty", lambda: False)():
            try:
                # Stop getpass before its fallback can echo input without consent.
                with warnings.catch_warnings():
                    warnings.simplefilter("error", GetPassWarning)
                    return getpass(prompt)
            except (GetPassWarning, OSError):
                pass
        self.output(
            "Input is visible and may remain in scrollback. Ask the other player to look away."
        )
        return self.input("Code Maker, enter the secret (visible): ")

    def _choose_secret(self, config: GameConfig) -> tuple[str, ...]:
        if config.code_maker is CodeMakerType.COMPUTER:
            return generate_secret(config)
        while True:
            raw = self._read_secret()
            try:
                secret = validate_code(raw, config)
                self.output("\n" * 40)
                self.output("Pass the device to the Code Breaker.")
                return secret
            except DomainError as exc:
                # Guess errors can quote invalid tokens. Never echo the maker's input.
                if exc.code == "DUPLICATES_NOT_ALLOWED":
                    self.output("This game does not allow duplicate colours.")
                else:
                    self.output(f"Enter exactly {config.code_length} pegs from the colour list.")

    def _number(self, prompt: str, minimum: int, maximum: int) -> int:
        while True:
            raw = self.input(prompt).strip()
            try:
                value = int(raw)
            except ValueError:
                self.output("Enter a whole number.")
                continue
            if minimum <= value <= maximum:
                return value
            self.output(f"Enter a number from {minimum} to {maximum}.")

    def _yes_no(self, prompt: str) -> bool:
        while True:
            raw = self.input(prompt).strip().casefold()
            if raw in {"y", "yes"}:
                return True
            if raw in {"n", "no"}:
                return False
            self.output("Enter y or n.")

    def show_scores(self) -> None:
        winners = [record for record in self.store.read() if record.result == GameStatus.WON.value]
        if not winners:
            self.output("No local wins yet.")
            return
        for daily, heading in ((False, "Local high scores"), (True, "Local daily high scores")):
            rows = [row for row in winners if (row.mode == GameMode.DAILY.value) == daily]
            if not rows:
                continue
            self.output(heading)
            self.output("Rank  Player                    Difficulty  Score  Attempts")
            for rank, record in enumerate(rows[:20], start=1):
                difficulty = translate_local(record.difficulty, self.locale)
                self.output(
                    f"{rank:>4}  {record.player_name[:24]:<24}  {difficulty:<10}  "
                    f"{record.score:>5}  {record.attempts_used}/{record.maximum_attempts}"
                )

    def show_history(self) -> None:
        records = sorted(self.store.read(), key=lambda row: row.timestamp, reverse=True)
        if not records:
            self.output("No local matches yet.")
            return
        wins = sum(row.result == GameStatus.WON.value for row in records)
        self.output(
            f"All matches: {len(records)} | Wins: {wins} | Win rate: {wins / len(records):.1%}"
        )
        self.output("Date (UTC)        Player                    Game        Result      Score")
        for row in records[:20]:
            game = "daily" if row.mode == GameMode.DAILY.value else row.difficulty
            result = translate_local(row.result, self.locale)
            self.output(
                f"{row.timestamp[:16].replace('T', ' ')}  {row.player_name[:24]:<24}  "
                f"{translate_local(game, self.locale):<10}  {result:<10}  {row.score:>5}"
            )

    def export_scores(self) -> None:
        destination = self.input("Export path [mastermind_scores.csv]: ").strip()
        try:
            path = self.store.export(Path(destination or "mastermind_scores.csv"))
        except (OSError, csv.Error, UnicodeError) as exc:
            self.output(f"Warning: scores could not be exported ({exc}).")
            return
        self.output(f"Scores exported to {path}.")
