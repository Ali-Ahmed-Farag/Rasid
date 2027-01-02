"""DE-T-060/030 (1B.3.2): fail-closed ingestion boundary tests.

There is no trusted production Qdrant writer in the repository, so the
write entry point must fail closed (``WRITER_UNAVAILABLE``) and no
public API may let an ordinary caller wrap an arbitrary callable as a
trusted destination-bound writer. ``prepare_point`` remains the safe
non-writing validation/identity path.
"""

from __future__ import annotations

import copy
import importlib
import inspect
import statistics
import sys
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cleaning.pipeline import clean_records  # noqa: E402
from cleaning.receipt import CleaningResult  # noqa: E402
from pii.loader import load_patterns  # noqa: E402
from qdrant.identity import IdentityInputError  # noqa: E402
from qdrant.ingestion import (  # noqa: E402
    REASON_AMBIGUOUS_IDENTITY_INPUT,
    REASON_CLEANING_PIPELINE_VERSION_MISMATCH,
    REASON_DESTINATION_MISMATCH,
    REASON_DESTINATION_UNAVAILABLE,
    REASON_INVALID_CLEANING_RESULT,
    REASON_INVALID_PAYLOAD_INDEX,
    REASON_PATTERNS_VERSION_MISMATCH,
    REASON_PURPOSE_NOT_QDRANT_ELIGIBLE,
    REASON_SOURCE_NOT_ACCEPTED,
    REASON_WRITER_UNAVAILABLE,
    IngestionGuardError,
    QdrantDestinationBinding,
    claims_current_binding,
    ingest_payload,
    prepare_point,
)
from qdrant.payload import PayloadValidationError, validate_payload  # noqa: E402
from test_qdrant_payload import valid_payload  # noqa: E402
from test_source_gate import complete_record  # noqa: E402

PATTERNS = load_patterns(
    Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json"
)
REPORT_ID = "00000000-0000-4000-8000-000000000001"
REPORT_POINT_ID = uuid.UUID("785094e0-64fa-5b91-9bb8-bd348d1bf290")
KB_POINT_ID = uuid.UUID("cd2e1f55-2560-578a-af5c-3c091479dd36")


def cleaned_result(payload=None, *, purpose="kb") -> CleaningResult:
    """Mint a genuine receipt by running the real cleaning pipeline."""

    record = dict(valid_payload("FactCheck") if payload is None else payload)
    record["purpose"] = purpose
    result = clean_records(
        complete_record(), [record], purpose=purpose, pattern_set=PATTERNS
    )
    assert len(result.payloads) == 1, result.quality_report
    return result


def forged_result(base: CleaningResult, **overrides) -> CleaningResult:
    """Build a receipt bypassing __init__ (simulates a forged receipt)."""

    forged = object.__new__(CleaningResult)
    values = {slot: getattr(base, slot) for slot in CleaningResult.__slots__}
    values.update(overrides)
    for name, value in values.items():
        object.__setattr__(forged, name, value)
    return forged


def forged_binding(**overrides) -> QdrantDestinationBinding:
    """Build a binding bypassing __post_init__ validation."""

    forged = object.__new__(QdrantDestinationBinding)
    values = {
        "destination_alias": "claims_current",
        "destination_purpose": "kb",
        "collection_name": "claims_v1_bge-m3",
    }
    values.update(overrides)
    for name, value in values.items():
        object.__setattr__(forged, name, value)
    return forged


class EvilDestinationWriter:
    """Sentinel fake whose real destination is another collection.

    It must never be invoked through the DE ingestion boundary: there
    is no public API that accepts it (or any callable) as a writer.
    """

    def __init__(self, destination="evil_other_collection") -> None:
        self.destination = destination
        self.writes: list[tuple[str, uuid.UUID, dict]] = []

    def __call__(self, point_id: uuid.UUID, payload: dict) -> None:
        self.writes.append((self.destination, point_id, copy.deepcopy(payload)))


class NoWriterApiTests(unittest.TestCase):
    """Phase 1B.3.2: no public arbitrary-callable writer construction."""

    def test_01_public_api_exposes_no_arbitrary_callable_factory(self) -> None:
        module = importlib.import_module("qdrant.ingestion")
        package = importlib.import_module("qdrant")
        for name in ("BoundQdrantWriter", "claims_current_writer"):
            self.assertFalse(hasattr(module, name), name)
            self.assertFalse(hasattr(package, name), name)
            self.assertNotIn(name, package.__all__)
        with self.assertRaises(AttributeError):
            importlib.import_module("qdrant.ingestion").BoundQdrantWriter  # type: ignore[attr-defined]

    def test_02_ingest_and_prepare_signatures_accept_no_writer(self) -> None:
        for fn in (ingest_payload, prepare_point):
            params = inspect.signature(fn).parameters
            self.assertNotIn("writer", params)
            self.assertNotIn("expected_purpose", params)
            self.assertNotIn("_writer", params)

    def test_03_evil_destination_callable_cannot_reach_write_operation(self) -> None:
        evil = EvilDestinationWriter()
        receipt = cleaned_result()
        # Positional callable, keyword callable, and prepare with writer:
        # every form is rejected at the signature level, before any body.
        with self.assertRaises(TypeError):
            ingest_payload(  # type: ignore[call-arg]
                receipt, evil, source_id="synthetic-source", record_id="record-001"
            )
        with self.assertRaises(TypeError):
            ingest_payload(  # type: ignore[call-arg]
                receipt, writer=evil, source_id="synthetic-source", record_id="record-001"
            )
        with self.assertRaises(TypeError):
            prepare_point(  # type: ignore[call-arg]
                receipt,
                binding=claims_current_binding(),
                writer=evil,
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(evil.writes, [])

    def test_04_valid_kb_receipt_cannot_trigger_write_while_unavailable(self) -> None:
        evil = EvilDestinationWriter()
        receipt = cleaned_result()
        for _ in range(2):
            with self.assertRaises(IngestionGuardError) as caught:
                ingest_payload(
                    receipt, source_id="synthetic-source", record_id="record-001"
                )
            self.assertEqual(caught.exception.reason, REASON_WRITER_UNAVAILABLE)
        self.assertEqual(evil.writes, [])


class PreparePointTests(unittest.TestCase):
    """prepare_point remains the safe non-writing validation path."""

    def test_valid_knowledge_base_record_prepares_with_frozen_point_id(self) -> None:
        payload = valid_payload("FactCheck")
        result = cleaned_result(payload)

        prepared = prepare_point(
            result,
            binding=claims_current_binding(),
            source_id="synthetic-source",
            record_id="record-001",
        )

        self.assertEqual(prepared.point_id, KB_POINT_ID)
        self.assertEqual(prepared.payload, validate_payload(payload))
        self.assertEqual(prepared.purpose, "kb")
        self.assertEqual(prepared.destination_alias, "claims_current")
        self.assertEqual(prepared.collection_name, "claims_v1_bge-m3")

    def test_valid_user_report_prepares_with_report_point_id(self) -> None:
        payload = valid_payload("UserReports")
        result = cleaned_result(payload)

        prepared = prepare_point(
            result, binding=claims_current_binding(), report_id=REPORT_ID
        )

        self.assertEqual(prepared.point_id, REPORT_POINT_ID)
        self.assertEqual(prepared.payload, validate_payload(payload))
        self.assertNotIn("reportId", prepared.payload)

    def test_point_identity_is_deterministic(self) -> None:
        result = cleaned_result()
        kwargs = dict(
            binding=claims_current_binding(),
            source_id="synthetic-source",
            record_id="record-001",
        )
        first = prepare_point(result, **kwargs)
        second = prepare_point(result, **kwargs)
        self.assertEqual(first.point_id, KB_POINT_ID)
        self.assertEqual(first.point_id, second.point_id)
        self.assertEqual(first.payload, second.payload)

    def test_prepare_does_not_mutate_receipt_payloads(self) -> None:
        result = cleaned_result(valid_payload("UserReports"))
        before = result.payloads
        prepared = prepare_point(
            result, binding=claims_current_binding(), report_id=REPORT_ID
        )
        prepared.payload["title"] = "mutated copy"
        self.assertEqual(result.payloads, before)

    def test_invalid_payload_never_prepares(self) -> None:
        payload = valid_payload("FactCheck")
        payload["category"] = "Unsure"
        record = dict(payload, purpose="kb")
        result = clean_records(
            complete_record(), [record], purpose="kb", pattern_set=PATTERNS
        )
        self.assertEqual(result.payloads, ())

        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                result,
                binding=claims_current_binding(),
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(caught.exception.reason, REASON_INVALID_PAYLOAD_INDEX)

    def test_structurally_invalid_payload_in_receipt_never_prepares(self) -> None:
        base = cleaned_result()
        invalid = dict(valid_payload("FactCheck"), category="Unsure")
        forged = forged_result(base, _payloads=(invalid,))

        with self.assertRaises(PayloadValidationError):
            prepare_point(
                forged,
                binding=claims_current_binding(),
                source_id="synthetic-source",
                record_id="record-001",
            )

    def test_invalid_report_identity_never_prepares(self) -> None:
        result = cleaned_result(valid_payload("UserReports"))
        with self.assertRaises(IdentityInputError):
            prepare_point(
                result, binding=claims_current_binding(), report_id="not-a-uuid"
            )

    def test_invalid_kb_identity_never_prepares(self) -> None:
        result = cleaned_result()
        with self.assertRaises(IdentityInputError):
            prepare_point(
                result,
                binding=claims_current_binding(),
                source_id="bad:source",
                record_id="record-001",
            )

    def test_ambiguous_identity_inputs_never_prepare(self) -> None:
        cases = (
            ("UserReports", {"report_id": REPORT_ID, "source_id": "x"}),
            ("UserReports", {"report_id": REPORT_ID, "record_id": "x"}),
            ("FactCheck", {"report_id": REPORT_ID, "source_id": "x", "record_id": "y"}),
        )
        for source_type, identity_kwargs in cases:
            with self.subTest(payload=source_type, kwargs=sorted(identity_kwargs)):
                result = cleaned_result(valid_payload(source_type))
                with self.assertRaises(IngestionGuardError) as caught:
                    prepare_point(
                        result, binding=claims_current_binding(), **identity_kwargs
                    )
                self.assertEqual(caught.exception.reason, REASON_AMBIGUOUS_IDENTITY_INPUT)

    def test_second_payload_in_batch_prepares_by_index(self) -> None:
        first = dict(valid_payload("FactCheck"), purpose="kb", title="Synthetic fact-check title")
        second = dict(valid_payload("FactCheck"), purpose="kb", title="Synthetic second title")
        result = clean_records(
            complete_record(), [first, second], purpose="kb", pattern_set=PATTERNS
        )
        prepared = prepare_point(
            result,
            binding=claims_current_binding(),
            payload_index=1,
            source_id="synthetic-source",
            record_id="record-002",
        )
        self.assertEqual(prepared.payload["title"], "Synthetic second title")


class CleaningReceiptGateTests(unittest.TestCase):
    """Receipt validation precedence holds on prepare and ingest paths."""

    def assert_prepare_rejected(self, candidate, reason, **kwargs):
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                candidate,
                binding=kwargs.pop("binding", claims_current_binding()),
                source_id=kwargs.pop("source_id", "synthetic-source"),
                record_id=kwargs.pop("record_id", "record-001"),
                **kwargs,
            )
        self.assertEqual(caught.exception.reason, reason)

    def assert_ingest_rejected(self, candidate, reason, **kwargs):
        # Ingest validates first, so deterministic validation failures
        # take precedence over WRITER_UNAVAILABLE.
        with self.assertRaises(IngestionGuardError) as caught:
            ingest_payload(
                candidate,
                source_id=kwargs.pop("source_id", "synthetic-source"),
                record_id=kwargs.pop("record_id", "record-001"),
                **kwargs,
            )
        self.assertEqual(caught.exception.reason, reason)

    def assert_rejected_everywhere(self, candidate, reason, **kwargs):
        self.assert_prepare_rejected(candidate, reason, **kwargs)
        self.assert_ingest_rejected(candidate, reason, **kwargs)

    def test_bare_valid_payload_rejected(self) -> None:
        self.assert_rejected_everywhere(
            valid_payload("FactCheck"), REASON_INVALID_CLEANING_RESULT
        )

    def test_non_receipt_values_rejected(self) -> None:
        for candidate in (None, "payload", [], 42):
            with self.subTest(candidate=type(candidate).__name__):
                self.assert_rejected_everywhere(
                    candidate, REASON_INVALID_CLEANING_RESULT
                )

    def test_rejected_source_decision_forgery_rejected(self) -> None:
        forged = forged_result(cleaned_result(), _source_decision="REJECTED")
        self.assert_rejected_everywhere(forged, REASON_SOURCE_NOT_ACCEPTED)

    def test_deferred_source_decision_forgery_rejected(self) -> None:
        forged = forged_result(cleaned_result(), _source_decision="DEFERRED")
        self.assert_rejected_everywhere(forged, REASON_SOURCE_NOT_ACCEPTED)

    def test_missing_provenance_rejected(self) -> None:
        base = cleaned_result()
        for overrides in (
            {"_source_id": ""},
            {"_source_id": "   "},
            {"_source_version": ""},
            {"_producer_token": None},
        ):
            with self.subTest(overrides=overrides):
                self.assert_rejected_everywhere(
                    forged_result(base, **overrides), REASON_INVALID_CLEANING_RESULT
                )

    def test_incorrect_patterns_version_rejected(self) -> None:
        forged = forged_result(cleaned_result(), _patterns_version="0.0.0-forged")
        self.assert_rejected_everywhere(forged, REASON_PATTERNS_VERSION_MISMATCH)

    def test_incorrect_pipeline_version_rejected(self) -> None:
        forged = forged_result(
            cleaned_result(), _cleaning_pipeline_version="de-cleaning-pipeline-v0"
        )
        self.assert_rejected_everywhere(
            forged, REASON_CLEANING_PIPELINE_VERSION_MISMATCH
        )

    def test_invalid_payload_index_rejected(self) -> None:
        result = cleaned_result()
        for bad_index in (1, -1, True, "0"):
            with self.subTest(payload_index=bad_index):
                self.assert_rejected_everywhere(
                    result, REASON_INVALID_PAYLOAD_INDEX, payload_index=bad_index
                )

    def test_mutated_payload_after_cleaning_stays_scrubbed_in_prepare(self) -> None:
        record = dict(valid_payload("FactCheck"), purpose="kb")
        record["text"] = "اتصل على test@example.com أو ٠١٠١٢٣٤٥٦٧٨"
        result = clean_records(
            complete_record(), [record], purpose="kb", pattern_set=PATTERNS
        )
        record["text"] = "FORGED raw test@example.com"
        handed_out = result.payloads
        handed_out[0]["text"] = "FORGED raw test@example.com"

        prepared = prepare_point(
            result,
            binding=claims_current_binding(),
            source_id="synthetic-source",
            record_id="record-001",
        )
        self.assertIn("[EMAIL]", prepared.payload["text"])
        self.assertNotIn("test@example.com", prepared.payload["text"])
        self.assertNotIn("FORGED", prepared.payload["text"])


class PurposeDestinationBindingTests(unittest.TestCase):
    """Phase 1B.3.2: kb-only prepare; write path fail-closed unavailable."""

    def assert_purpose_rejected(self, result):
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                result,
                binding=claims_current_binding(),
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(
            caught.exception.reason, REASON_PURPOSE_NOT_QDRANT_ELIGIBLE
        )
        # Ingest validates purpose before the unavailable failure.
        with self.assertRaises(IngestionGuardError) as caught:
            ingest_payload(
                result, source_id="synthetic-source", record_id="record-001"
            )
        self.assertEqual(
            caught.exception.reason, REASON_PURPOSE_NOT_QDRANT_ELIGIBLE
        )

    def test_01_kb_receipt_prepares_and_ingest_fails_closed_unavailable(self) -> None:
        binding = claims_current_binding()
        self.assertEqual(binding.destination_alias, "claims_current")
        self.assertEqual(binding.destination_purpose, "kb")
        self.assertEqual(binding.collection_name, "claims_v1_bge-m3")

        receipt = cleaned_result()
        prepared = prepare_point(
            receipt,
            binding=binding,
            source_id="synthetic-source",
            record_id="record-001",
        )
        self.assertEqual(prepared.point_id, KB_POINT_ID)

        with self.assertRaises(IngestionGuardError) as caught:
            ingest_payload(
                receipt, source_id="synthetic-source", record_id="record-001"
            )
        self.assertEqual(caught.exception.reason, REASON_WRITER_UNAVAILABLE)

    def test_02_incompatible_destination_metadata_is_rejected(self) -> None:
        for overrides in (
            {"destination_alias": "claims_evil"},
            {"destination_alias": "claims_v1_bge-m3"},
            {"destination_purpose": "baseline"},
            {"destination_purpose": "test_open"},
            {"collection_name": "evil_collection"},
            {"collection_name": "claims_v1_"},
        ):
            with self.subTest(overrides=overrides):
                values = {
                    "destination_alias": "claims_current",
                    "destination_purpose": "kb",
                    "collection_name": "claims_v1_bge-m3",
                }
                values.update(overrides)
                with self.assertRaises(IngestionGuardError) as caught:
                    QdrantDestinationBinding(**values)
                self.assertEqual(caught.exception.reason, REASON_DESTINATION_MISMATCH)

        evil = EvilDestinationWriter()
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                cleaned_result(),
                binding=forged_binding(destination_alias="claims_evil"),
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(caught.exception.reason, REASON_DESTINATION_MISMATCH)
        self.assertEqual(evil.writes, [])

    def test_03_baseline_receipt_rejected(self) -> None:
        self.assert_purpose_rejected(cleaned_result(purpose="baseline"))

    def test_04_prompt_examples_receipt_rejected(self) -> None:
        self.assert_purpose_rejected(cleaned_result(purpose="prompt_examples"))

    def test_05_test_open_receipt_rejected(self) -> None:
        self.assert_purpose_rejected(cleaned_result(purpose="test_open"))

    def test_06_test_egy_receipt_rejected(self) -> None:
        self.assert_purpose_rejected(cleaned_result(purpose="test_egy"))

    def test_07_caller_purpose_or_callable_cannot_override_anything(self) -> None:
        self.assertNotIn("expected_purpose", inspect.signature(ingest_payload).parameters)
        self.assertNotIn("writer", inspect.signature(ingest_payload).parameters)
        evil = EvilDestinationWriter()
        with self.assertRaises(TypeError):
            ingest_payload(  # type: ignore[call-arg]
                cleaned_result(purpose="baseline"),
                evil,
                expected_purpose="kb",
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(evil.writes, [])

    def test_08_destination_mismatch_performs_no_write(self) -> None:
        evil = EvilDestinationWriter()
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                cleaned_result(),
                binding=forged_binding(destination_purpose="baseline"),
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(caught.exception.reason, REASON_DESTINATION_MISMATCH)
        self.assertEqual(evil.writes, [])

    def test_09_missing_or_unknown_purpose_fails_closed(self) -> None:
        base = cleaned_result()
        for bad_purpose in ("invented", "", None, 42):
            with self.subTest(purpose=bad_purpose):
                forged = forged_result(base, _purpose=bad_purpose)
                self.assert_purpose_rejected_invalid(forged)
        with self.assertRaises(IngestionGuardError) as caught:
            claims_current_binding("/nonexistent/embeddings.json")
        self.assertEqual(caught.exception.reason, REASON_DESTINATION_UNAVAILABLE)

    def test_10_binding_must_equal_canonical_config_binding(self) -> None:
        # Correct binding (canonical and value-equal forged) passes.
        for binding in (claims_current_binding(), forged_binding()):
            prepared = prepare_point(
                cleaned_result(),
                binding=binding,
                source_id="synthetic-source",
                record_id="record-001",
            )
            self.assertEqual(prepared.collection_name, "claims_v1_bge-m3")
        # Regex-valid but incorrect collection (forged or constructed)
        # and incorrect alias/purpose all fail authoritative comparison.
        for binding in (
            forged_binding(collection_name="claims_v1_wrong"),
            QdrantDestinationBinding(
                destination_alias="claims_current",
                destination_purpose="kb",
                collection_name="claims_v1_wrong",
            ),
            forged_binding(destination_alias="claims_evil"),
            forged_binding(destination_purpose="baseline"),
        ):
            with self.subTest(binding=binding):
                with self.assertRaises(IngestionGuardError) as caught:
                    prepare_point(
                        cleaned_result(),
                        binding=binding,
                        source_id="synthetic-source",
                        record_id="record-001",
                    )
                self.assertEqual(caught.exception.reason, REASON_DESTINATION_MISMATCH)

    def test_11_unavailable_or_invalid_config_fails_closed(self) -> None:
        import json
        import tempfile
        from unittest import mock

        from qdrant import ingestion
        from sources.embedding_candidate import (
            CandidateConfigError,
            load_candidate_config as real_load_candidate_config,
        )

        binding = claims_current_binding()
        with mock.patch.object(
            ingestion,
            "load_candidate_config",
            side_effect=CandidateConfigError("candidate config: unreadable"),
        ):
            with self.assertRaises(IngestionGuardError) as caught:
                prepare_point(
                    cleaned_result(),
                    binding=binding,
                    source_id="synthetic-source",
                    record_id="record-001",
                )
            self.assertEqual(caught.exception.reason, REASON_DESTINATION_UNAVAILABLE)

        with tempfile.TemporaryDirectory() as tmp:
            bad_config = Path(tmp) / "embeddings.json"
            bad_config.write_text(
                json.dumps(
                    {
                        "modelId": "synthetic-model",
                        "version": "a" * 40,
                        "modelSlug": "BAD_SLUG!",
                        "vectorSize": 1024,
                    }
                ),
                encoding="utf-8",
            )
            with mock.patch.object(
                ingestion,
                "load_candidate_config",
                side_effect=lambda _path=None: real_load_candidate_config(bad_config),
            ):
                with self.assertRaises(IngestionGuardError) as caught:
                    prepare_point(
                        cleaned_result(),
                        binding=binding,
                        source_id="synthetic-source",
                        record_id="record-001",
                    )
                self.assertEqual(
                    caught.exception.reason, REASON_DESTINATION_UNAVAILABLE
                )

    def test_12_no_writer_callable_accepted_on_any_entry_point(self) -> None:
        self.assertNotIn("writer", inspect.signature(prepare_point).parameters)
        self.assertNotIn("writer", inspect.signature(ingest_payload).parameters)
        evil = EvilDestinationWriter()
        with self.assertRaises(TypeError):
            prepare_point(  # type: ignore[call-arg]
                cleaned_result(),
                binding=claims_current_binding(),
                writer=evil,
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(evil.writes, [])

    def assert_purpose_rejected_invalid(self, forged):
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(
                forged,
                binding=claims_current_binding(),
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(caught.exception.reason, REASON_INVALID_CLEANING_RESULT)

    def test_12_no_cross_purpose_relabeling_path_exists(self) -> None:
        result = cleaned_result(purpose="baseline")
        for attr in ("with_purpose", "relabel", "rebind", "as_purpose"):
            self.assertFalse(hasattr(result, attr), attr)
        with self.assertRaises(AttributeError):
            result.purpose = "kb"  # type: ignore[misc]
        self.assertEqual(result.purpose, "baseline")
        self.assert_purpose_rejected(result)


class UserReportsPrivacyTests(unittest.TestCase):
    def test_prepared_user_report_payload_exposes_no_identity_data(self) -> None:
        result = cleaned_result(valid_payload("UserReports"))

        prepared = prepare_point(
            result, binding=claims_current_binding(), report_id=REPORT_ID
        )

        self.assertEqual(prepared.point_id, REPORT_POINT_ID)
        self.assertEqual(
            set(prepared.payload),
            {
                "sourceType",
                "title",
                "url",
                "text",
                "category",
                "sourceName",
                "license",
                "datasetVersion",
                "ingestedAt",
            },
        )
        self.assertEqual(
            prepared.payload["title"],
            "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        )
        self.assertIsNone(prepared.payload["url"])
        for forbidden_key in ("reportId", "sourceId", "recordId", "evidenceId"):
            self.assertNotIn(forbidden_key, prepared.payload)
        self.assertNotIn(REPORT_ID, prepared.payload.values())
        self.assertNotIn(str(prepared.point_id), prepared.payload.values())

    def test_quoted_title_or_url_never_prepares(self) -> None:
        for mutate in (
            lambda payload: payload.update(title="Quoted private report title"),
            lambda payload: payload.update(url="https://example.org/private-report"),
        ):
            with self.subTest(mutate=mutate):
                payload = valid_payload("UserReports")
                mutate(payload)
                record = dict(payload, purpose="kb")
                result = clean_records(
                    complete_record(), [record], purpose="kb", pattern_set=PATTERNS
                )
                self.assertEqual(result.payloads, ())
                with self.assertRaises(IngestionGuardError):
                    prepare_point(
                        result,
                        binding=claims_current_binding(),
                        report_id=REPORT_ID,
                    )


def run_ingestion_benchmark(
    iterations: int = 2000,
    *,
    rounds: int = 5,
    warmup_iterations: int = 200,
) -> dict:
    """Measure the guarded prepare path (no writer exists to invoke)."""

    if iterations < 1 or rounds < 1 or warmup_iterations < 0:
        raise ValueError("iterations/rounds must be positive and warmup non-negative")

    valid_result = cleaned_result()
    bare_invalid = valid_payload("FactCheck")
    bare_invalid["category"] = "Unsure"
    bare_private_url = valid_payload("FactCheck")
    bare_private_url["url"] = "http://127.0.0.1/a"
    binding = claims_current_binding()

    def attempt(candidate) -> bool:
        try:
            prepare_point(
                candidate,
                binding=binding,
                source_id="synthetic-source",
                record_id="record-001",
            )
        except (PayloadValidationError, IngestionGuardError):
            return False
        return True

    for _ in range(warmup_iterations):
        attempt(valid_result)
        attempt(bare_invalid)
        attempt(bare_private_url)

    def measure(candidate) -> dict:
        durations: list[float] = []
        accepted = 0
        rejected = 0
        for _ in range(rounds):
            started = time.perf_counter()
            for _ in range(iterations):
                if attempt(candidate):
                    accepted += 1
                else:
                    rejected += 1
            durations.append((time.perf_counter() - started) / iterations)
        return {
            "iterations_per_round": iterations,
            "rounds": rounds,
            "validations": iterations * rounds,
            "accepted": accepted,
            "rejected": rejected,
            "median_seconds_per_validation": statistics.median(durations),
            "average_seconds_per_validation": sum(durations) / len(durations),
        }

    return {
        "methodology": (
            "warmup excluded; valid kb receipt prepare vs bare invalid "
            "payloads (rejected at the receipt boundary) measured "
            "separately over multiple rounds; the write boundary is "
            "unavailable (WRITER_UNAVAILABLE) and no writer callable "
            "exists to invoke; deterministic synthetic fixtures; no "
            "network or Qdrant client"
        ),
        "warmup_iterations": warmup_iterations,
        "valid": measure(valid_result),
        "early_invalid": measure(bare_invalid),
        "late_invalid": measure(bare_private_url),
    }


class IngestionBenchmarkSmokeTests(unittest.TestCase):
    def test_ingestion_benchmark_smoke(self) -> None:
        result = run_ingestion_benchmark(iterations=25, rounds=2, warmup_iterations=5)
        self.assertEqual(result["valid"]["accepted"], 50)
        self.assertNotIn("writer_calls", result["valid"])
        self.assertEqual(result["early_invalid"]["rejected"], 50)
        self.assertEqual(result["late_invalid"]["rejected"], 50)
        for category in ("valid", "early_invalid", "late_invalid"):
            self.assertGreaterEqual(result[category]["median_seconds_per_validation"], 0.0)


class IngestionBoundaryTests(unittest.TestCase):
    def test_ingestion_module_has_no_network_or_qdrant_client_imports(self) -> None:
        module_path = Path(prepare_point.__code__.co_filename)
        source = module_path.read_text(encoding="utf-8")
        for forbidden in (
            "import qdrant",
            "from qdrant_client",
            "import requests",
            "import socket",
            "import http.client",
            "urlopen",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)

    def test_ingestion_module_does_not_import_cleaning_pipeline(self) -> None:
        module_path = Path(prepare_point.__code__.co_filename)
        source = module_path.read_text(encoding="utf-8")
        self.assertNotIn("from cleaning.pipeline", source)
        self.assertNotIn("import cleaning.pipeline", source)

    def test_ingestion_module_exposes_no_writer_wrapper(self) -> None:
        module_path = Path(prepare_point.__code__.co_filename)
        source = module_path.read_text(encoding="utf-8")
        self.assertNotIn("class BoundQdrantWriter", source)
        self.assertNotIn("def claims_current_writer", source)
        self.assertNotIn("Callable[[uuid.UUID, dict[str, Any]], Any]", source)


if __name__ == "__main__":
    unittest.main()
