"""How long summaries and entries should be. The one place these numbers live:
the prompts receive them in each call's header, and a new file outside its
range gets a warning."""

from __future__ import annotations

# Share of the source's words, (low, high). Guides, not limits.
MEDIUM_SUMMARY = (0.05, 0.10)
HIGH_SUMMARY = (0.10, 0.15)
ENTRY = {"half": (0.25, 0.35), "quarter": (0.20, 0.30), "year": (0.40, 0.50)}
# A low-significance summary is 1-3 sentences.
LOW_SUMMARY_WORDS = 100


def high_summary_range(original_words: int) -> tuple[int, int]:
    low, high = HIGH_SUMMARY
    # The minimums keep a short, dense conversation from being squeezed.
    return max(int(original_words * low), 500), max(int(original_words * high), 750)


def medium_summary_range(original_words: int) -> tuple[int, int]:
    low, high = MEDIUM_SUMMARY
    return max(int(original_words * low), 150), max(int(original_words * high), 400)


def summary_range(significance: str, original_words: int) -> tuple[int, int] | None:
    """None for a significance that isn't one of the three tiers."""
    if significance == "high":
        return high_summary_range(original_words)
    if significance == "medium":
        return medium_summary_range(original_words)
    if significance == "low":
        return 0, LOW_SUMMARY_WORDS
    return None


def entry_range(tier: str, source_words: int) -> tuple[int, int]:
    low, high = ENTRY[tier]
    return int(source_words * low), max(int(source_words * high), 750)


def warning(words: int, expected: tuple[int, int] | None) -> str | None:
    if expected is None or expected[0] <= words <= expected[1]:
        return None
    low, high = expected
    side = "over" if words > high else "under"
    return (
        f"    ⚠ {words:,} words, {side} the {low:,}–{high:,} range. "
        "To redo it: summarize -u <uuid> -f. For an entry, delete its "
        "synthesized_at in pipeline-data/state.json, then synthesize -p <period>."
    )
