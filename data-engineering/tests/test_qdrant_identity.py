"""DE-T-060 Unit 1: frozen UUIDv5 identity generation tests."""

from __future__ import annotations

import copy
import hashlib
import json
import statistics
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant.identity import (  # noqa: E402
    REASON_CONTRACT_INVALID,
    REASON_CONTRACT_UNREADABLE,
    REASON_INVALID_RECORD_ID,
    REASON_INVALID_REPORT_ID,
    REASON_INVALID_SOURCE_ID,
    IdentityContractError,
    IdentityInputError,
    default_identity_contract_path,
    knowledge_base_point_id,
    load_identity_contract,
    report_point_id,
)

REPORT_NAMESPACE = "16dee9a1-5b6c-4112-a05f-6f323ff0441a"
KB_NAMESPACE = "2410ed76-05e7-4124-be8f-5faabf946553"
REPORT_VECTOR_NAME = "00000000-0000-4000-8000-000000000001"
REPORT_VECTOR_EXPECTED = "785094e0-64fa-5b91-9bb8-bd348d1bf290"
KB_VECTOR_NAME = "synthetic-source:record-001"
KB_VECTOR_EXPECTED = "cd2e1f55-2560-578a-af5c-3c091479dd36"


def _sha1_uuid5(namespace: str, name: str) -> str:
    digest = bytearray(
        hashlib.sha1(uuid.UUID(namespace).bytes + name.encode("utf-8")).digest()[:16]
    )
    digest[6] = (digest[6] & 0x0F) | 0x50
    digest[8] = (digest[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(digest)))


class FrozenVectorTests(unittest.TestCase):
    def test_report_vector_matches_both_calculations(self) -> None:
        result = report_point_id(REPORT_VECTOR_NAME)
        self.assertEqual(str(result), REPORT_VECTOR_EXPECTED)
        self.assertEqual(
            str(uuid.uuid5(uuid.UUID(REPORT_NAMESPACE), REPORT_VECTOR_NAME)),
            REPORT_VECTOR_EXPECTED,
        )
        self.assertEqual(_sha1_uuid5(REPORT_NAMESPACE, REPORT_VECTOR_NAME), REPORT_VECTOR_EXPECTED)

    def test_knowledge_base_vector_matches_both_calculations(self) -> None:
        result = knowledge_base_point_id("synthetic-source", "record-001")
        self.assertEqual(str(result), KB_VECTOR_EXPECTED)
        self.assertEqual(
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), KB_VECTOR_NAME)),
            KB_VECTOR_EXPECTED,
        )
        self.assertEqual(_sha1_uuid5(KB_NAMESPACE, KB_VECTOR_NAME), KB_VECTOR_EXPECTED)

    def test_contract_data_matches_frozen_values_and_vectors(self) -> None:
        contract = load_identity_contract()
        namespaces = {entry["label"]: entry["uuid"] for entry in contract["namespaces"]}
        self.assertEqual(
            namespaces,
            {
                "RasidReportNamespace": REPORT_NAMESPACE,
                "RasidKbNamespace": KB_NAMESPACE,
            },
        )
        vectors = {entry["kind"]: entry for entry in contract["test_vectors"]}
        self.assertEqual(vectors["report"]["expected_uuidv5"], REPORT_VECTOR_EXPECTED)
        self.assertEqual(vectors["knowledge_base"]["expected_uuidv5"], KB_VECTOR_EXPECTED)


class ReportIdentityTests(unittest.TestCase):
    def test_canonical_report_ids_are_deterministic(self) -> None:
        first = report_point_id(REPORT_VECTOR_NAME)
        second = report_point_id(REPORT_VECTOR_NAME)
        self.assertEqual(first, second)
        self.assertEqual(first.version, 5)

    def test_non_canonical_report_ids_are_rejected_without_normalization(self) -> None:
        invalid_values = (
            "00000000-0000-4000-8000-00000000000A",
            "00000000000040008000000000000001",
            "{00000000-0000-4000-8000-000000000001}",
            " 00000000-0000-4000-8000-000000000001",
            "00000000-0000-4000-8000-000000000001 ",
            "",
            None,
            123,
        )
        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(IdentityInputError) as caught:
                    report_point_id(value)
                self.assertEqual(caught.exception.reason, REASON_INVALID_REPORT_ID)


class KnowledgeBaseIdentityTests(unittest.TestCase):
    def test_serialization_is_exact_utf8_without_normalization(self) -> None:
        source_id = "Example-Source"
        record_id = "Record-Ä"
        result = knowledge_base_point_id(source_id, record_id)
        expected_name = "Example-Source:Record-Ä"
        self.assertEqual(
            str(result),
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), expected_name)),
        )
        self.assertEqual(_sha1_uuid5(KB_NAMESPACE, expected_name), str(result))

    def test_colon_in_record_id_is_preserved_after_first_separator(self) -> None:
        result = knowledge_base_point_id("source", "record:with:colons")
        self.assertEqual(
            str(result),
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), "source:record:with:colons")),
        )

    def test_colon_in_source_id_is_rejected(self) -> None:
        with self.assertRaises(IdentityInputError) as caught:
            knowledge_base_point_id("bad:source", "record-001")
        self.assertEqual(caught.exception.reason, REASON_INVALID_SOURCE_ID)

    def test_non_string_components_are_rejected(self) -> None:
        cases = (
            ((None, "record"), REASON_INVALID_SOURCE_ID),
            (("source", None), REASON_INVALID_RECORD_ID),
            ((123, "record"), REASON_INVALID_SOURCE_ID),
            (("source", 123), REASON_INVALID_RECORD_ID),
        )
        for (source_id, record_id), reason in cases:
            with self.subTest(source_id=source_id, record_id=record_id):
                with self.assertRaises(IdentityInputError) as caught:
                    knowledge_base_point_id(source_id, record_id)
                self.assertEqual(caught.exception.reason, reason)

    def test_empty_components_are_not_rejected_by_identity_layer(self) -> None:
        # Empty-value policy remains unspecified at the contract level; this
        # test only records that the identity layer invents no such rejection.
        self.assertEqual(
            str(knowledge_base_point_id("", "record")),
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), ":record")),
        )
        self.assertEqual(
            str(knowledge_base_point_id("source", "")),
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), "source:")),
        )

    def test_namespaces_are_separated(self) -> None:
        self.assertNotEqual(
            str(report_point_id(REPORT_VECTOR_NAME)),
            str(uuid.uuid5(uuid.UUID(KB_NAMESPACE), REPORT_VECTOR_NAME)),
        )
        self.assertNotEqual(
            str(knowledge_base_point_id("synthetic-source", "record-001")),
            str(uuid.uuid5(uuid.UUID(REPORT_NAMESPACE), KB_VECTOR_NAME)),
        )


class ContractLoadingTests(unittest.TestCase):
    def test_default_contract_path_is_module_relative(self) -> None:
        expected = (
            Path(__file__).resolve().parents[1]
            / "contracts"
            / "qdrant"
            / "identity-contract.json"
        )
        self.assertEqual(default_identity_contract_path(), expected)

    def test_missing_contract_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing-identity-contract.json"
            with self.assertRaises(IdentityContractError) as caught:
                load_identity_contract(missing)
        self.assertEqual(caught.exception.reason, REASON_CONTRACT_UNREADABLE)

    def test_malformed_contract_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "identity-contract.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(IdentityContractError) as caught:
                load_identity_contract(path)
        self.assertEqual(caught.exception.reason, REASON_CONTRACT_INVALID)

    def test_tampered_test_vector_fails_closed(self) -> None:
        contract = copy.deepcopy(load_identity_contract())
        contract["test_vectors"][0]["expected_uuidv5"] = "00000000-0000-5000-8000-000000000000"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "identity-contract.json"
            path.write_text(json.dumps(contract), encoding="utf-8")
            with self.assertRaises(IdentityContractError) as caught:
                load_identity_contract(path)
        self.assertEqual(caught.exception.reason, REASON_CONTRACT_INVALID)

    def test_mutating_loaded_contract_does_not_change_cached_namespaces(self) -> None:
        contract = load_identity_contract()
        contract["namespaces"][0]["uuid"] = "00000000-0000-4000-8000-000000000000"
        self.assertEqual(str(report_point_id(REPORT_VECTOR_NAME)), REPORT_VECTOR_EXPECTED)


def run_identity_benchmark(
    iterations: int = 2000,
    *,
    rounds: int = 5,
    warmup_iterations: int = 200,
) -> dict:
    """Measure report/KB identity generation without inventing a target."""

    if iterations < 1 or rounds < 1 or warmup_iterations < 0:
        raise ValueError("iterations/rounds must be positive and warmup non-negative")

    def measure_report() -> None:
        report_point_id(REPORT_VECTOR_NAME)

    def measure_kb() -> None:
        knowledge_base_point_id("synthetic-source", "record-001")

    for _ in range(warmup_iterations):
        measure_report()
        measure_kb()

    def measure(operation) -> dict:
        durations: list[float] = []
        calls = 0
        for _ in range(rounds):
            started = time.perf_counter()
            for _ in range(iterations):
                operation()
                calls += 1
            durations.append((time.perf_counter() - started) / iterations)
        return {
            "iterations_per_round": iterations,
            "rounds": rounds,
            "validations": iterations * rounds,
            "calls": calls,
            "median_seconds_per_validation": statistics.median(durations),
            "average_seconds_per_validation": sum(durations) / len(durations),
        }

    return {
        "methodology": (
            "warmup excluded; report and knowledge-base UUIDv5 generation "
            "measured separately over multiple rounds; cached frozen "
            "namespaces; deterministic synthetic inputs; no network"
        ),
        "warmup_iterations": warmup_iterations,
        "report": measure(measure_report),
        "knowledge_base": measure(measure_kb),
    }


class IdentityBenchmarkSmokeTests(unittest.TestCase):
    def test_identity_benchmark_smoke(self) -> None:
        result = run_identity_benchmark(iterations=25, rounds=2, warmup_iterations=5)
        for category in ("report", "knowledge_base"):
            with self.subTest(category=category):
                self.assertEqual(result[category]["calls"], 50)
                self.assertGreaterEqual(result[category]["median_seconds_per_validation"], 0.0)


if __name__ == "__main__":
    unittest.main()
