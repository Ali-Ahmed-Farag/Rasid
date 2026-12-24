"""Bind writer output to a detached, scrubbed request-local evidence snapshot."""

import json
from dataclasses import dataclass

from rasid_ai.errors import ServiceError
from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.pii_gate import scrub_text
from rasid_ai.verdict_output import (
    parse_bilingual_verdict_output,
    parse_verdict_output,
)


class WriterEvidenceSnapshot:
    """Internal snapshot, not a sandbox against trusted application code."""

    __slots__ = ("_sources", "_evidence")

    def __init__(self, sources, evidence):
        self._sources = tuple(sources)
        self._evidence = tuple(evidence)

    def __repr__(self):
        return "<WriterEvidenceSnapshot content redacted>"

    def prompt_evidence(self):
        """Return detached scrubbed text; omit URLs and private metadata."""
        return [
            {"evidence_index": index, "text": text}
            for index, (source_index, text) in enumerate(self._evidence)
        ]


@dataclass(frozen=True, repr=False)
class BoundVerdict:
    """Keep a parsed draft tied to the snapshot supplied for that call."""

    _snapshot: WriterEvidenceSnapshot
    draft: object

    def __repr__(self):
        return "<BoundVerdict content redacted>"


@dataclass(frozen=True, repr=False)
class WriterCitations:
    """Retained sources and per-reason positions for later assembly."""

    sources: list[dict]
    reason_source_indices: tuple[tuple[int, ...], ...]

    def __repr__(self):
        return "<WriterCitations content redacted>"


def prepare_writer_evidence(
    contract, research, *, evidence_scrubber, max_evidence,
):
    """Prepare research evidence using explicit limits and the privacy gate.

    The caller supplies actual research output. This validates linkage and
    structure, not provenance, licensing, semantic support or scrub quality.
    """
    failed = False
    prepared = None
    sources = None
    try:
        if (
            type(research) is not FactResearchResult
            or type(max_evidence) is not int or max_evidence <= 0
            or type(research.sources) is not list
            or len(research.sources) > 8
            or type(research.evidence) is not tuple
            or len(research.evidence) > max_evidence
        ):
            raise ValueError("Invalid evidence bundle.")

        sources = tuple(
            json.dumps(contract.validate_source({
                "type": source["type"], "title": source["title"],
                "url": source["url"],
            }), allow_nan=False)
            for source in research.sources
        )
        prepared = []
        for item in research.evidence:
            if (
                type(item.source_index) is not int
                or not 0 <= item.source_index < len(sources)
                or not isinstance(item.text, str)
            ):
                raise ValueError("Invalid source linkage.")
            prepared.append((item.source_index, item.text))
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None

    cleaned = tuple(
        (source_index, scrub_text(text, evidence_scrubber))
        for source_index, text in prepared
    )
    return WriterEvidenceSnapshot(sources, cleaned)


def parse_bound_verdict(raw, snapshot):
    if type(snapshot) is not WriterEvidenceSnapshot:
        raise ServiceError("internal_error")
    draft = parse_verdict_output(raw, evidence_count=len(snapshot._evidence))
    return BoundVerdict(snapshot, draft)


def parse_bound_bilingual_verdict(raw, snapshot):
    """Bind an explicit bilingual draft to this request's evidence."""
    if type(snapshot) is not WriterEvidenceSnapshot:
        raise ServiceError("internal_error")

    draft = parse_bilingual_verdict_output(
        raw, evidence_count=len(snapshot._evidence)
    )
    return BoundVerdict(snapshot, draft)


def resolve_writer_citations(snapshot, bound):
    """Resolve only this snapshot's references, preserving first use order."""
    if (
        type(snapshot) is not WriterEvidenceSnapshot
        or type(bound) is not BoundVerdict
        or bound._snapshot is not snapshot
    ):
        raise ServiceError("internal_error")

    sources = []
    positions = {}
    reason_indices = []
    for reason in bound.draft.reasons:
        indices = []
        for evidence_index in reason.evidence_indices:
            source_index, text = snapshot._evidence[evidence_index]
            source = json.loads(snapshot._sources[source_index])
            key = (source["type"], source["url"] or source["title"])
            if key not in positions:
                positions[key] = len(sources)
                sources.append(source)
            output_index = positions[key]
            if output_index not in indices:
                indices.append(output_index)
        reason_indices.append(tuple(indices))
    return WriterCitations(sources, tuple(reason_indices))
