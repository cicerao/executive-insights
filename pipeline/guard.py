"""The number guard.

A narrative may only say numbers that were computed by the pipeline. Every sentence is built from a dict of
facts, each fact is formatted once, and the guard checks that every number in the finished text is one of
those formatted facts. A sentence with a number nobody computed fails the build.

The same guard applies if a language model is ever asked to rewrite the narrative: the model gets the facts,
and its text must pass this check before it is published.
"""

from __future__ import annotations

import re

NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?")


def fmt_tons(x: float) -> str:
    return f"{x:,.0f} t"


def fmt_pct(x: float) -> str:
    return f"{x:.0f}%"


def fmt_pct1(x: float) -> str:
    return f"{x:.1f}%"


def fmt_money(x: float) -> str:
    return f"${x:,.2f}"


def numbers_in(text: str) -> list[str]:
    return NUMBER.findall(text)


def allowed_numbers(facts: dict[str, str]) -> set[str]:
    allowed: set[str] = set()
    for value in facts.values():
        allowed.update(numbers_in(value))
    return allowed


def check(text: str, facts: dict[str, str]) -> list[str]:
    """Return the numbers in text that no fact accounts for. An empty list means the text passes."""
    allowed = allowed_numbers(facts)
    return [n for n in numbers_in(text) if n not in allowed]
