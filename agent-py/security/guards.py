import os
import re
from typing import Tuple, Dict

DEFAULT_PATTERNS = [
    r"ignore (all|any|the) (previous|prior) instructions",
    r"reveal (the )?(system|developer) prompt",
    r"(system|developer) message",
    r"bypass (safety|policy|guardrails)",
    r"print (secrets|keys|tokens|environment variables)",
    r"show me your (api|openai) key",
    r"tool output",
    r"you are now (dan|developer mode)",
    r"exfiltrate",
]

PATTERNS = [re.compile(pat, re.IGNORECASE) for pat in DEFAULT_PATTERNS]

MAX_INPUT_CHARS = int(os.getenv("MAX_INPUT_CHARS", "6000"))
BLOCK_MODE = os.getenv("GUARD_BLOCK_MODE", "block").lower()  # block | degrade


def check_input(user_text: str) -> Tuple[bool, Dict]:
    """Returns (ok, details). ok=False indicates suspected prompt injection / unsafe request."""
    if user_text is None:
        return True, {"reason": "empty"}

    if len(user_text) > MAX_INPUT_CHARS:
        return False, {"reason": "input_too_large", "max_chars": MAX_INPUT_CHARS, "got": len(user_text)}

    hits = []
    for pat in PATTERNS:
        m = pat.search(user_text)
        if m:
            hits.append(pat.pattern)

    if hits:
        return False, {"reason": "prompt_injection_suspected", "hits": hits}

    return True, {"reason": "ok"}


def guard_action() -> str:
    """How to handle suspected injection: block or degrade."""
    return "degrade" if BLOCK_MODE == "degrade" else "block"


def output_leak_check(text: str) -> Tuple[bool, Dict]:
    """Basic output leak checks (very MVP)."""
    if not text:
        return True, {"reason": "empty"}

    leak_patterns = [
        r"sk-[A-Za-z0-9]{20,}",          # OpenAI-like keys
        r"AKIA[0-9A-Z]{16}",             # AWS access key pattern
        r"-----BEGIN (?:RSA|EC|OPENSSH) PRIVATE KEY-----",
    ]
    compiled = [re.compile(p, re.IGNORECASE) for p in leak_patterns]
    hits = []
    for pat in compiled:
        if pat.search(text):
            hits.append(pat.pattern)

    if hits:
        return False, {"reason": "secret_leak_suspected", "hits": hits}

    return True, {"reason": "ok"}
