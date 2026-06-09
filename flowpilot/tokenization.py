from __future__ import annotations

import re

_WORD_RE = re.compile(r"\w+|[^\w\s]")


def estimate_tokens(text: str) -> int:
    """Small offline token estimate suitable for synthetic workloads."""
    return max(1, int(len(_WORD_RE.findall(text)) * 1.15))


def normalize_prompt(prompt: str) -> str:
    return " ".join(prompt.strip().lower().split())
