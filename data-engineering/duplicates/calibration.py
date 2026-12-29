"""Versioned threshold-calibration framework for DE-T-032.

This framework evaluates *authorized genuine labeled pairs* supplied by the
owner. It cannot establish pair provenance, authorize a Test Set, or approve
a threshold by itself. Synthetic pairs in unit tests validate framework
behavior only and must never be reported as calibration recall.

Final threshold acceptance requires:
- an authorized genuine labeled sample (owner-supplied, provenance recorded),
- recall >= 0.95 on that sample,
- calibration record explicitly marked final and approved by the owner,
- matching normalization/algorithm/engine/model versions.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

from .approval import ApprovalBindingError, verify_approval_binding
from .cosine import COSINE_ALGORITHM_VERSION
from .engine import (
    ENGINE_VERSION,
    MIN_FINAL_RECALL,
    TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
    compare_records,
)
from .exact import NORMALIZATION_VERSION
from .ngram import NGRAM_ALGORITHM_VERSION

CALIBRATION_FRAMEWORK_VERSION = "de-calibration-v1"
BOUNDARY_MARGIN = 0.05
_LABELS = frozenset({"duplicate", "non_duplicate"})
_AUTHORITATIVE_VERSIONS: dict[str, str] = {
    "normalizationVersion": NORMALIZATION_VERSION,
    "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
    "engineVersion": ENGINE_VERSION,
    "cosineAlgorithmVersion": COSINE_ALGORITHM_VERSION,
}


class CalibrationError(ValueError):
    """Calibration metadata or labeled-pair input is invalid or incompatible."""


def _validate_model_identity(value: object) -> dict[str, str] | None:
    if value is None:
        return None
    if (
        type(value) is not dict
        or set(value) != {"modelId", "revision"}
        or any(type(item) is not str or not item.strip() for item in value.values())
    ):
        raise CalibrationError("malformed modelIdentity")
    return dict(value)


def _check_version_fields(
    doc: dict[str, Any],
    *,
    required_fields: tuple[str, ...],
) -> None:
    """Check authoritative version fields with stable, explicit reason codes."""

    for field in required_fields:
        if field not in doc:
            raise CalibrationError(f"CALIBRATION_VERSION_FIELD_MISSING:{field}")
        if type(doc[field]) is not str or not doc[field].strip():
            raise CalibrationError(f"CALIBRATION_VERSION_FIELD_INVALID:{field}")
        if doc[field] != _AUTHORITATIVE_VERSIONS[field]:
            raise CalibrationError(f"CALIBRATION_VERSION_INCOMPATIBLE:{field}")


def validate_calibration(doc: object) -> dict[str, Any]:
    """Validate calibration metadata; never infer approval or provenance."""

    if type(doc) is not dict:
        raise CalibrationError("calibration must be an object")
    required = {
        "calibrationVersion",
        "sampleId",
        "sampleVersion",
        "sourceProvenance",
        "sampleAuthorized",
        "normalizationVersion",
        "ngramAlgorithmVersion",
        "engineVersion",
        "threshold",
        "thresholdStatus",
        "approved",
    }
    if not required.issubset(doc):
        raise CalibrationError("calibration metadata is incomplete")
    for key in (
        "calibrationVersion",
        "sampleId",
        "sampleVersion",
        "sourceProvenance",
        "normalizationVersion",
        "ngramAlgorithmVersion",
        "engineVersion",
    ):
        if type(doc[key]) is not str or not doc[key].strip():
            raise CalibrationError(f"calibration {key} must be non-empty")
    if doc["calibrationVersion"] != CALIBRATION_FRAMEWORK_VERSION:
        raise CalibrationError("unsupported calibration framework version")
    if type(doc["sampleAuthorized"]) is not bool or type(doc["approved"]) is not bool:
        raise CalibrationError("authorization and approval flags must be booleans")
    if doc["thresholdStatus"] not in {"temporary", "final"}:
        raise CalibrationError("thresholdStatus must be temporary or final")
    threshold = doc["threshold"]
    if type(threshold) is bool or not isinstance(threshold, (int, float)):
        raise CalibrationError("threshold must be a finite number")
    if not math.isfinite(float(threshold)) or not 0.0 <= float(threshold) <= 1.0:
        raise CalibrationError("threshold must be within [0, 1]")

    _validate_model_identity(doc.get("modelIdentity"))
    return dict(doc)


def check_calibration_compatibility(
    calibration: dict[str, Any],
    *,
    model_identity: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Fail closed when versions or model identity do not match the current code."""

    doc = validate_calibration(calibration)
    _check_version_fields(
        doc,
        required_fields=("normalizationVersion", "ngramAlgorithmVersion", "engineVersion"),
    )
    if "cosineAlgorithmVersion" in doc:
        _check_version_fields(doc, required_fields=("cosineAlgorithmVersion",))
    recorded_model = _validate_model_identity(doc.get("modelIdentity"))
    if model_identity is not None or recorded_model is not None:
        if recorded_model != _validate_model_identity(model_identity):
            raise CalibrationError("calibration modelIdentity is incompatible")
    return {
        "action": "check-calibration-compatibility",
        "status": "ok",
        "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
    }


def _validate_pairs(pairs: Sequence[dict[str, Any]]) -> None:
    if isinstance(pairs, (str, bytes)) or not isinstance(pairs, Sequence) or not pairs:
        raise CalibrationError("at least one labeled pair is required")
    seen: set[str] = set()
    for index, pair in enumerate(pairs):
        if type(pair) is not dict:
            raise CalibrationError(f"pair {index} must be an object")
        required = {"pairId", "label", "textA", "textB"}
        if not required.issubset(pair):
            raise CalibrationError(f"pair {index} is incomplete")
        pair_id = pair["pairId"]
        if type(pair_id) is not str or not pair_id.strip() or pair_id in seen:
            raise CalibrationError("pairId must be unique and non-empty")
        seen.add(pair_id)
        if pair["label"] not in _LABELS:
            raise CalibrationError(f"pair {index} has an invalid label")


def evaluate_labeled_pairs(
    pairs: Sequence[dict[str, Any]],
    calibration: dict[str, Any],
    *,
    model_identity: dict[str, str] | None = None,
    expected_dimension: int | None = None,
) -> dict[str, Any]:
    """Evaluate authorized genuine labeled pairs and return a content-free report."""

    doc = validate_calibration(calibration)
    check_calibration_compatibility(doc, model_identity=model_identity)
    if not doc["sampleAuthorized"]:
        raise CalibrationError("labeled sample is not authorized by the owner")
    _validate_pairs(pairs)

    threshold = float(doc["threshold"])
    metrics = {"true_positive": 0, "false_negative": 0, "false_positive": 0, "true_negative": 0}
    boundary_ids: list[str] = []
    for pair in pairs:
        vector_pair = None
        if "vectorA" in pair or "vectorB" in pair:
            if "vectorA" not in pair or "vectorB" not in pair:
                raise CalibrationError("both vectorA and vectorB are required when vectors are used")
            vector_pair = (pair["vectorA"], pair["vectorB"])
        try:
            result = compare_records(
                pair["textA"],
                pair["textB"],
                vector_pair=vector_pair,
                near_threshold=threshold,
                expected_dimension=expected_dimension,
            )
        except ValueError as exc:
            raise CalibrationError("invalid labeled pair input") from None

        predicted = result["classification"] in {"exact_duplicate", "candidate_near_duplicate"}
        actual = pair["label"] == "duplicate"
        if predicted and actual:
            metrics["true_positive"] += 1
        elif not predicted and actual:
            metrics["false_negative"] += 1
        elif predicted and not actual:
            metrics["false_positive"] += 1
        else:
            metrics["true_negative"] += 1

        near_scores = [
            score
            for method, score in result["methodScores"].items()
            if method != "exact"
        ]
        if near_scores and any(
            abs(score - threshold) <= BOUNDARY_MARGIN for score in near_scores
        ):
            boundary_ids.append(pair["pairId"])

    positives = metrics["true_positive"] + metrics["false_negative"]
    if positives == 0:
        raise CalibrationError("labeled sample contains no positive duplicate pairs")
    recall = metrics["true_positive"] / positives
    negatives = metrics["true_negative"] + metrics["false_positive"]
    precision = (
        metrics["true_positive"] / (metrics["true_positive"] + metrics["false_positive"])
        if (metrics["true_positive"] + metrics["false_positive"]) > 0
        else None
    )

    final_eligible = (
        doc["thresholdStatus"] == "final"
        and doc["approved"]
        and recall >= MIN_FINAL_RECALL
    )
    status = "final_accepted" if final_eligible else "temporary_unapproved"

    return {
        "action": "calibration-report",
        "status": status,
        "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
        "sampleId": doc["sampleId"],
        "sampleVersion": doc["sampleVersion"],
        "pairCount": len(pairs),
        "threshold": threshold,
        "thresholdStatus": doc["thresholdStatus"],
        "approvalState": "approved" if doc["approved"] else "pending",
        "recall": recall,
        "precision": precision,
        "metrics": metrics,
        "boundaryCaseIds": boundary_ids,
        "normalizationVersion": NORMALIZATION_VERSION,
        "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
        "cosineAlgorithmVersion": COSINE_ALGORITHM_VERSION,
        "engineVersion": ENGINE_VERSION,
        "modelIdentity": model_identity or doc.get("modelIdentity"),
        "expectedVectorDimension": expected_dimension,
        "minFinalRecall": MIN_FINAL_RECALL,
        "limitations": [
            "Provenance and authorization of the labeled sample are declared by the caller and are not independently verified by code.",
            "Test Sets must never be used as calibration/build data.",
            "A temporary 0.90 threshold remains build-blocking until final calibration.",
        ],
    }


def require_approved_calibration(
    report: dict[str, Any] | None,
    *,
    model_identity: dict[str, str] | None = None,
    expected_dimension: int | None = None,
    approved_report_digest: str | None = None,
) -> dict[str, Any]:
    """Fail closed unless an approved final calibration report meets all gates."""

    if report is None:
        raise CalibrationError("calibration report is missing")
    if type(report) is not dict:
        raise CalibrationError("calibration report must be an object")
    if approved_report_digest is not None:
        try:
            verify_approval_binding(report, approved_report_digest)
        except ApprovalBindingError as exc:
            raise CalibrationError(str(exc)) from None
    if report.get("calibrationVersion") != CALIBRATION_FRAMEWORK_VERSION:
        raise CalibrationError("CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE")
    if report.get("action") != "calibration-report":
        raise CalibrationError("CALIBRATION_REPORT_ACTION_INVALID")
    _check_version_fields(
        report,
        required_fields=(
            "normalizationVersion",
            "ngramAlgorithmVersion",
            "engineVersion",
            "cosineAlgorithmVersion",
        ),
    )
    if report.get("status") != "final_accepted":
        raise CalibrationError("calibration is temporary or not approved")
    if report.get("thresholdStatus") != "final" or report.get("approvalState") != "approved":
        raise CalibrationError("calibration is not final and approved")
    recall = report.get("recall")
    if type(recall) is bool or not isinstance(recall, (int, float)):
        raise CalibrationError("CALIBRATION_RECALL_INVALID")
    if not math.isfinite(float(recall)) or not 0.0 <= float(recall) <= 1.0:
        raise CalibrationError("CALIBRATION_RECALL_INVALID")
    if recall < MIN_FINAL_RECALL:
        raise CalibrationError("calibration recall below 0.95")
    recorded_model = _validate_model_identity(report.get("modelIdentity"))
    expected_model = _validate_model_identity(model_identity)
    if recorded_model != expected_model and (
        expected_model is not None or recorded_model is not None
    ):
        raise CalibrationError("calibration modelIdentity is incompatible")
    if expected_dimension is not None:
        if (
            type(expected_dimension) is not int
            or expected_dimension <= 0
        ):
            raise CalibrationError("CALIBRATION_VECTOR_DIMENSION_INVALID")
        if "expectedVectorDimension" not in report:
            raise CalibrationError("CALIBRATION_VECTOR_DIMENSION_MISSING")
        if report["expectedVectorDimension"] != expected_dimension:
            raise CalibrationError("CALIBRATION_VECTOR_DIMENSION_INCOMPATIBLE")
    return {
        "action": "require-approved-calibration",
        "status": "ok",
        "sampleId": report.get("sampleId"),
        "sampleVersion": report.get("sampleVersion"),
        "recall": report["recall"],
    }


__all__ = [
    "BOUNDARY_MARGIN",
    "CALIBRATION_FRAMEWORK_VERSION",
    "CalibrationError",
    "check_calibration_compatibility",
    "evaluate_labeled_pairs",
    "require_approved_calibration",
    "validate_calibration",
]
