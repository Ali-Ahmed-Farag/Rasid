"""Rank explicit caller-supplied evidence scores without choosing a model."""

import math

from rasid_ai.errors import ServiceError


def rank_evidence_scores(scores, *, limit, minimum_score):
    """Return original positions ordered by descending finite score.

    Equal scores preserve original order. The threshold is inclusive.
    minimum_score=None disables filtering. All policy inputs are explicit.
    Scores do not establish source approval, truth or semantic support.
    Callers must compute scores locally and bind them to the same candidate
    snapshot they select from. This function performs no provider calls.
    """
    failed = False
    result = None
    try:
        if (
            type(scores) not in (list, tuple)
            or type(limit) is not int or limit <= 0
            or (
                minimum_score is not None
                and (
                    type(minimum_score) not in (int, float)
                    or not math.isfinite(minimum_score)
                )
            )
        ):
            raise ValueError("Invalid ranking policy.")

        checked = tuple(scores)
        if any(
            type(score) not in (int, float) or not math.isfinite(score)
            for score in checked
        ):
            raise ValueError("Invalid evidence score.")

        ordered = sorted(
            enumerate(checked),
            key=lambda item: (-item[1], item[0]),
        )
        result = [
            index for index, score in ordered
            if minimum_score is None or score >= minimum_score
        ][:limit]
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result
