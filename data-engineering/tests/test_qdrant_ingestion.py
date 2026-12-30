"""DE-T-060 Unit 2: ingestion guard tests with a fake writer only."""

from __future__ import annotations

import copy
import statistics
import sys
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from qdrant.identity import IdentityInputError  # noqa: E402
from qdrant.ingestion import (  # noqa: E402
    REASON_AMBIGUOUS_IDENTITY_INPUT,
    REASON_INVALID_WRITER,
    IngestionGuardError,
    ingest_payload,
    prepare_point,
)
from qdrant.payload import PayloadValidationError, validate_payload  # noqa: E402
from test_qdrant_payload import valid_payload  # noqa: E402

REPORT_ID = "00000000-0000-4000-8000-000000000001"
REPORT_POINT_ID = uuid.UUID("785094e0-64fa-5b91-9bb8-bd348d1bf290")
KB_POINT_ID = uuid.UUID("cd2e1f55-2560-578a-af5c-3c091479dd36")


class FakeWriter:
    """Records successful writes only; optionally fails before storing."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[uuid.UUID, dict]] = []
        self.stored: list[tuple[uuid.UUID, dict]] = []

    def __call__(self, point_id: uuid.UUID, payload: dict) -> None:
        self.calls.append((point_id, copy.deepcopy(payload)))
        if self.fail:
            raise RuntimeError("simulated writer failure")
        self.stored.append((point_id, copy.deepcopy(payload)))


class IngestionGuardTests(unittest.TestCase):
    def test_valid_knowledge_base_record_reaches_writer_once_with_frozen_point_id(self) -> None:
        writer = FakeWriter()
        payload = valid_payload("FactCheck")

        point_id = ingest_payload(
            payload,
            writer,
            source_id="synthetic-source",
            record_id="record-001",
        )

        self.assertEqual(point_id, KB_POINT_ID)
        self.assertEqual(writer.stored, [(KB_POINT_ID, validate_payload(payload))])
        self.assertEqual(len(writer.calls), 1)

    def test_valid_user_report_reaches_writer_once_with_report_point_id(self) -> None:
        writer = FakeWriter()
        payload = valid_payload("UserReports")

        point_id = ingest_payload(payload, writer, report_id=REPORT_ID)

        self.assertEqual(point_id, REPORT_POINT_ID)
        self.assertEqual(writer.stored, [(REPORT_POINT_ID, validate_payload(payload))])
        self.assertNotIn("reportId", writer.stored[0][1])

    def test_invalid_payload_never_reaches_writer(self) -> None:
        writer = FakeWriter()
        payload = valid_payload("FactCheck")
        payload["category"] = "Unsure"

        with self.assertRaises(PayloadValidationError):
            ingest_payload(payload, writer, source_id="synthetic-source", record_id="record-001")

        self.assertEqual(writer.calls, [])
        self.assertEqual(writer.stored, [])

    def test_invalid_report_identity_never_reaches_writer(self) -> None:
        writer = FakeWriter()

        with self.assertRaises(IdentityInputError):
            ingest_payload(valid_payload("UserReports"), writer, report_id="not-a-uuid")

        self.assertEqual(writer.calls, [])

    def test_invalid_kb_identity_never_reaches_writer(self) -> None:
        writer = FakeWriter()

        with self.assertRaises(IdentityInputError):
            ingest_payload(
                valid_payload("FactCheck"),
                writer,
                source_id="bad:source",
                record_id="record-001",
            )

        self.assertEqual(writer.calls, [])

    def test_ambiguous_identity_inputs_never_reach_writer(self) -> None:
        cases = (
            (valid_payload("UserReports"), {"report_id": REPORT_ID, "source_id": "x"}),
            (valid_payload("UserReports"), {"report_id": REPORT_ID, "record_id": "x"}),
            (
                valid_payload("FactCheck"),
                {"report_id": REPORT_ID, "source_id": "x", "record_id": "y"},
            ),
        )
        for payload, identity_kwargs in cases:
            with self.subTest(payload=payload["sourceType"], kwargs=sorted(identity_kwargs)):
                writer = FakeWriter()
                with self.assertRaises(IngestionGuardError) as caught:
                    ingest_payload(payload, writer, **identity_kwargs)
                self.assertEqual(caught.exception.reason, REASON_AMBIGUOUS_IDENTITY_INPUT)
                self.assertEqual(writer.calls, [])

    def test_non_callable_writer_is_rejected_after_successful_prepare(self) -> None:
        with self.assertRaises(IngestionGuardError) as caught:
            ingest_payload(
                valid_payload("FactCheck"),
                None,  # type: ignore[arg-type]
                source_id="synthetic-source",
                record_id="record-001",
            )
        self.assertEqual(caught.exception.reason, REASON_INVALID_WRITER)

    def test_writer_failure_propagates_and_stores_nothing(self) -> None:
        writer = FakeWriter(fail=True)

        with self.assertRaises(RuntimeError):
            ingest_payload(
                valid_payload("FactCheck"),
                writer,
                source_id="synthetic-source",
                record_id="record-001",
            )

        self.assertEqual(len(writer.calls), 1)
        self.assertEqual(writer.stored, [])

    def test_repeated_ingestion_is_deterministic(self) -> None:
        writer = FakeWriter()
        payload = valid_payload("FactCheck")

        first = ingest_payload(payload, writer, source_id="synthetic-source", record_id="record-001")
        second = ingest_payload(payload, writer, source_id="synthetic-source", record_id="record-001")

        self.assertEqual(first, second)
        self.assertEqual([call[0] for call in writer.calls], [KB_POINT_ID, KB_POINT_ID])
        self.assertEqual(writer.calls[0][1], writer.calls[1][1])

    def test_prepare_point_does_not_mutate_input_or_add_identity_fields(self) -> None:
        payload = valid_payload("UserReports")
        original = copy.deepcopy(payload)

        prepared = prepare_point(payload, report_id=REPORT_ID)

        self.assertEqual(payload, original)
        self.assertEqual(prepared.point_id, REPORT_POINT_ID)
        self.assertEqual(prepared.payload, validate_payload(original))
        self.assertNotIn("reportId", prepared.payload)
        self.assertNotIn("evidenceId", prepared.payload)


class UserReportsPrivacyTests(unittest.TestCase):
    def test_stored_user_report_payload_exposes_no_identity_data(self) -> None:
        writer = FakeWriter()

        point_id = ingest_payload(valid_payload("UserReports"), writer, report_id=REPORT_ID)

        self.assertEqual(len(writer.stored), 1)
        stored_point_id, stored_payload = writer.stored[0]
        self.assertEqual(stored_point_id, point_id)
        self.assertEqual(
            set(stored_payload),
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
            stored_payload["title"],
            "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        )
        self.assertIsNone(stored_payload["url"])
        for forbidden_key in ("reportId", "sourceId", "recordId", "evidenceId"):
            self.assertNotIn(forbidden_key, stored_payload)
        self.assertNotIn(REPORT_ID, stored_payload.values())
        self.assertNotIn(str(point_id), stored_payload.values())

    def test_quoted_title_or_url_never_reaches_writer(self) -> None:
        for mutate in (
            lambda payload: payload.update(title="Quoted private report title"),
            lambda payload: payload.update(url="https://example.org/private-report"),
        ):
            with self.subTest(mutate=mutate):
                writer = FakeWriter()
                payload = valid_payload("UserReports")
                mutate(payload)
                with self.assertRaises(PayloadValidationError):
                    ingest_payload(payload, writer, report_id=REPORT_ID)
                self.assertEqual(writer.calls, [])


class _CountingWriter:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, point_id, payload) -> None:
        self.calls += 1


def run_ingestion_benchmark(
    iterations: int = 2000,
    *,
    rounds: int = 5,
    warmup_iterations: int = 200,
) -> dict:
    """Measure guarded ingestion paths without inventing a target."""

    if iterations < 1 or rounds < 1 or warmup_iterations < 0:
        raise ValueError("iterations/rounds must be positive and warmup non-negative")

    valid_case = valid_payload("FactCheck")
    early_invalid = valid_payload("FactCheck")
    early_invalid["category"] = "Unsure"
    late_invalid = valid_payload("FactCheck")
    late_invalid["url"] = "http://127.0.0.1/a"

    def attempt(payload, writer) -> bool:
        try:
            ingest_payload(
                payload,
                writer,
                source_id="synthetic-source",
                record_id="record-001",
            )
        except PayloadValidationError:
            return False
        return True

    counting_writer = _CountingWriter()
    for _ in range(warmup_iterations):
        attempt(valid_case, counting_writer)
        attempt(early_invalid, counting_writer)
        attempt(late_invalid, counting_writer)

    def measure(payload) -> dict:
        writer = _CountingWriter()
        durations: list[float] = []
        accepted = 0
        rejected = 0
        for _ in range(rounds):
            started = time.perf_counter()
            for _ in range(iterations):
                if attempt(payload, writer):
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
            "writer_calls": writer.calls,
            "median_seconds_per_validation": statistics.median(durations),
            "average_seconds_per_validation": sum(durations) / len(durations),
        }

    return {
        "methodology": (
            "warmup excluded; valid, early-invalid (unknown category), and "
            "late-invalid (private-IP URL) ingestion measured separately "
            "over multiple rounds with a counting fake writer; "
            "deterministic synthetic fixtures; no network or Qdrant client"
        ),
        "warmup_iterations": warmup_iterations,
        "valid": measure(valid_case),
        "early_invalid": measure(early_invalid),
        "late_invalid": measure(late_invalid),
    }


class IngestionBenchmarkSmokeTests(unittest.TestCase):
    def test_ingestion_benchmark_smoke(self) -> None:
        result = run_ingestion_benchmark(iterations=25, rounds=2, warmup_iterations=5)
        self.assertEqual(result["valid"]["accepted"], 50)
        self.assertEqual(result["valid"]["writer_calls"], 50)
        self.assertEqual(result["early_invalid"]["rejected"], 50)
        self.assertEqual(result["early_invalid"]["writer_calls"], 0)
        self.assertEqual(result["late_invalid"]["rejected"], 50)
        self.assertEqual(result["late_invalid"]["writer_calls"], 0)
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


if __name__ == "__main__":
    unittest.main()
