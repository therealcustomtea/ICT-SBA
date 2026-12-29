from __future__ import annotations

from dataclasses import replace

from .models import GameConfig, GameState, GameStatus, ScoreBreakdown


def calculate_score(
    config: GameConfig,
    *,
    status: GameStatus,
    attempts_used: int,
    elapsed_seconds: float,
) -> ScoreBreakdown:
    """Calculate the points awarded for a terminal game.

    ``elapsed_seconds`` remains part of the public call signature because callers
    persist it for leaderboard tie-breaking. Time never contributes points.
    """

    if status is not GameStatus.WON:
        return ScoreBreakdown(attempts=0, difficulty=0, time=0, total=0)
    attempts_component = max(0, config.max_attempts - attempts_used + 1) * 100
    difficulty_component = (
        config.code_length * 50
        + len(config.colours) * 20
        + (100 if config.duplicates_allowed else 0)
    )
    return ScoreBreakdown(
        attempts=attempts_component,
        difficulty=difficulty_component,
        time=0,
        total=max(0, attempts_component + difficulty_component),
    )


def calculate_local_daily_score(state: GameState) -> ScoreBreakdown:
    """Apply a speed bonus only to the separate, offline daily competition."""
    if state.score is None or state.started_at is None or state.completed_at is None:
        raise ValueError("A completed game is required.")
    bonus = 0
    if state.status is GameStatus.WON:
        elapsed = max(0, int((state.completed_at - state.started_at).total_seconds()))
        bonus = max(0, state.config.time_bonus_cap - elapsed)
    return replace(
        state.score, time=bonus, total=state.score.total + bonus, version="local_daily_v1"
    )
