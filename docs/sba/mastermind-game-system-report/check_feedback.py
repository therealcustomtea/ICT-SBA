"""Check every pair of four-position codes over the first five colours."""

from collections import Counter
from itertools import product

from mastermind_core import calculate_feedback


def check_all() -> None:
    codes = list(product("RBGYW", repeat=4))
    totals: Counter[int] = Counter()
    for secret in codes:
        for guess in codes:
            # Count all possible colour matches first, including the exact ones.
            matches = sum(min(secret.count(c), guess.count(c)) for c in "RBGYW")
            exact = sum(a == b for a, b in zip(secret, guess, strict=True))
            result = calculate_feedback(secret, guess)
            if (result.black, result.white) != (exact, matches - exact):
                raise AssertionError((secret, guess, result))
            totals[exact] += 1
    print(f"{sum(totals.values())} pairs matched. Counts by exact match: {sorted(totals.items())}")


if __name__ == "__main__":
    check_all()
