from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from mastermind_core import (
    GameMode,
    abandon_game,
    calculate_local_daily_score,
    create_game,
    daily_challenge_id,
    derive_daily_secret,
    get_preset,
    submit_guess,
)


def test_daily_is_deterministic_and_date_bound() -> None:
    key = b"a" * 32
    config = get_preset("normal")
    first = derive_daily_secret(date(2026, 7, 15), config, key)
    assert first == derive_daily_secret(date(2026, 7, 15), config, key)
    assert first != derive_daily_secret(date(2026, 7, 16), config, key)
    assert daily_challenge_id(date(2026, 7, 15)) == ("2026-07-15:rules_v1:daily_hmac_v1")


def test_daily_rejection_sampling_is_deterministic_for_ten_colours() -> None:
    config = get_preset("expert")
    values = [derive_daily_secret(date(2026, 1, day), config, b"z" * 32) for day in range(1, 20)]
    assert values == [
        derive_daily_secret(date(2026, 1, day), config, b"z" * 32) for day in range(1, 20)
    ]
    assert all(set(secret).issubset(set(config.colours)) for secret in values)


@pytest.mark.parametrize(("elapsed", "bonus"), [(0, 60), (12, 48), (60, 0), (90, 0)])
def test_only_won_local_daily_games_get_a_capped_bonus(elapsed: int, bonus: int) -> None:
    start = datetime(2026, 7, 15, tzinfo=UTC)
    config = replace(get_preset("normal"), time_bonus_cap=60, ranked=False)
    state = create_game(config, GameMode.DAILY, at=start)
    with pytest.raises(ValueError, match="completed"):
        calculate_local_daily_score(state)
    assert calculate_local_daily_score(abandon_game(state)).total == 0
    won = submit_guess(state, "RBGY", "RBGY", at=start + timedelta(seconds=elapsed))
    assert won.score and won.score.time == 0
    daily = calculate_local_daily_score(won)
    assert daily.time == bonus and daily.total == won.score.total + bonus
