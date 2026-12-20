"""Validate internal writer JSON without choosing confidence or sufficiency policy."""

import json
import math
from dataclasses import dataclass

from rasid_ai.errors import InvalidModelOutput
from rasid_ai.output_text import validate_display_text


@dataclass(frozen=True, repr=False)
class VerdictReason:
    """A proposed explanation with request-local evidence positions."""

    text: str
    evidence_indices: tuple[int, ...]

    def __repr__(self):
        return "<VerdictReason content redacted>"


@dataclass(frozen=True, repr=False)
class VerdictDraft:
    """Validated shape only; semantic support and policy approval remain needed."""

    verdict: str
    category: str | None
    confidence: float
    summary: str
    reasons: tuple[VerdictReason, ...]

    def __repr__(self):
        return "<VerdictDraft content redacted>"


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key.")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Nonstandard JSON constant.")


def parse_verdict_output(raw, *, evidence_count):
    """Parse internal writer output against this request's evidence count.

    Caller must bind the same ordered evidence snapshot to prompt and parser.
    Numeric references alone do not prove provenance or semantic support.
    No sources proposed by a model are accepted. No public schema is changed.
    """
    failed = False
    draft = None
    try:
        if (
            not isinstance(raw, str)
            or type(evidence_count) is not int or evidence_count < 0
        ):
            raise ValueError("Invalid parser input.")

        value = json.loads(
            raw, object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
        if type(value) is not dict or set(value) != {
            "verdict", "category", "confidence", "summary", "reasons"
        }:
            raise ValueError("Invalid writer fields.")

        verdict = value["verdict"]
        category = value["category"]
        if not isinstance(verdict, str) or verdict not in {
            "Safe", "Suspicious", "Dangerous", "Unsure"
        }:
            raise ValueError("Invalid verdict.")
        if category is None:
            if verdict != "Unsure":
                raise ValueError("Null category requires Unsure.")
        elif not isinstance(category, str) or category not in {
            "Scam", "Misinformation", "Normal"
        }:
            raise ValueError("Invalid category.")

        confidence = value["confidence"]
        if (
            type(confidence) not in (int, float)
            or not math.isfinite(confidence)
            or not 0 <= confidence <= 1
        ):
            raise ValueError("Invalid confidence.")

        summary = value["summary"]
        validate_display_text(summary)
        if len(summary) > 280:
            raise ValueError("Summary exceeds limit.")

        reasons = value["reasons"]
        if type(reasons) is not list or len(reasons) > 5:
            raise ValueError("Invalid reason collection.")

        checked = []
        for reason in reasons:
            if type(reason) is not dict or set(reason) != {
                "text", "evidence_indices"
            }:
                raise ValueError("Invalid reason fields.")
            text = reason["text"]
            validate_display_text(text)
            if len(text) > 160:
                raise ValueError("Reason exceeds limit.")
            indices = reason["evidence_indices"]
            if (
                type(indices) is not list or not indices
                or any(
                    type(i) is not int or not 0 <= i < evidence_count
                    for i in indices
                )
                or len(set(indices)) != len(indices)
            ):
                raise ValueError("Invalid evidence reference.")
            checked.append(VerdictReason(text, tuple(indices)))

        draft = VerdictDraft(
            verdict, category, float(confidence), summary, tuple(checked)
        )
    except Exception:
        failed = True

    if failed:
        raise InvalidModelOutput() from None
    return draft
