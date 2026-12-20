"""DE-owned Python reference for the shared PII contract (DE-T-050).

Standard library only, Python 3.11+, deterministic, no network.
See contracts/pii/HANDOFF.md for the Backend/DS handoff.
"""

from .engine import ScrubFailedError, scrub
from .loader import (
    ALLOWED_PLACEHOLDERS,
    Case,
    ContractError,
    Pattern,
    PatternSet,
    ZeroLengthPatternError,
    load_cases,
    load_patterns,
)
from .normalize import NORMALIZATION_ORDER, normalize, normalize_with_map

__all__ = [
    "ALLOWED_PLACEHOLDERS",
    "NORMALIZATION_ORDER",
    "Case",
    "ContractError",
    "Pattern",
    "PatternSet",
    "ScrubFailedError",
    "ZeroLengthPatternError",
    "load_cases",
    "load_patterns",
    "normalize",
    "normalize_with_map",
    "scrub",
]
