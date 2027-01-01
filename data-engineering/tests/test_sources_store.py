"""DE-T-030 (1C.2 Subtask 2): committed source store tests.

Synthetic/temp fixtures only; the committed store is inspected
read-only. No real dataset bytes are involved.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sources.store import (  # noqa: E402
    STORE_VERSION,
    SourceStoreError,
    default_store_path,
    get_approved_source,
    load_approved_sources,
    verify_pin_bytes,
)
from test_source_gate import complete_record  # noqa: E402

SHA_A = "a" * 64


def make_store(sources, *, version=STORE_VERSION):
    return {"storeVersion": version, "note": "synthetic test store", "sources": sources}


def make_entry(source_id="synthetic-fixture-001", purposes=("kb",), adapter="synthetic", pins=None, mode="qdrant-payload"):
    record = complete_record()
    record["sourceId"] = source_id
    return {
        "sourceId": source_id,
        "approvedPurposes": list(purposes),
        "adapter": adapter,
        "artifactMode": mode,
        "pins": pins if pins is not None else [{"file": "data/x.parquet", "sha256": SHA_A, "byteLength": None, "acquiredAt": None}],
        "record": record,
    }


def write_store(tmp: Path, doc) -> Path:
    path = tmp / "store.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return path


class CommittedStoreTests(unittest.TestCase):
    """The Git-tracked store must validate and stay deterministic."""

    def test_committed_store_loads_and_validates(self):
        sources = load_approved_sources()
        self.assertEqual(sorted(sources), ["afnd", "arafacts"])
        self.assertEqual(sources["arafacts"]["approvedPurposes"], ["kb"])
        self.assertEqual(sources["afnd"]["approvedPurposes"], ["baseline"])
        for source in sources.values():
            pins = source["pins"]
            self.assertEqual(len(pins), 1)
            self.assertEqual(len(pins[0]["sha256"]), 64)  # never truncated
            self.assertGreaterEqual(len(pins[0]["file"]), 8)

    def test_committed_arafacts_pin_sha_is_exact_approved_value(self):
        # Direct exact-value pin; no dependency on local-only docs
        # (the local-only DE task document is intentionally unpublished,
        # so CI over tracked files alone must be able to run this).
        source = get_approved_source("arafacts")
        ara_sha = source["pins"][0]["sha256"]
        self.assertEqual(
            ara_sha,
            "01e06be3ca6d28124102c00f36006f00a1870e728a00dd414b5a9189cecded61",
        )
        self.assertEqual(len(ara_sha), 64)

    def test_loading_is_deterministic(self):
        first = json.dumps(load_approved_sources(), sort_keys=True)
        second = json.dumps(load_approved_sources(), sort_keys=True)
        self.assertEqual(first, second)

    def test_default_store_path_is_committed_file(self):
        self.assertTrue(default_store_path().is_file())
        self.assertEqual(default_store_path().name, "approved-sources.json")


class StoreValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_rejects_unreadable_and_invalid_json(self):
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(self.base / "missing.json")
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_UNREADABLE")
        bad = self.base / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(bad)
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_INVALID_JSON")

    def test_rejects_unknown_store_version(self):
        path = write_store(self.base, make_store([make_entry()], version="other-v9"))
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(path)
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_VERSION_UNSUPPORTED")

    def test_rejects_malformed_record(self):
        entry = make_entry()
        entry["record"] = {"sourceId": "x"}
        path = write_store(self.base, make_store([entry]))
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(path)
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_RECORD_INVALID")

    def test_rejects_duplicate_source_ids(self):
        path = write_store(self.base, make_store([make_entry(), make_entry()]))
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(path)
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_DUPLICATE_ID")

    def test_rejects_unknown_or_duplicate_purposes(self):
        for purposes in (["invented"], ["kb", "kb"], [], ["kb", None]):
            with self.subTest(purposes=purposes):
                path = write_store(self.base, make_store([make_entry(purposes=purposes)]))
                with self.assertRaises(SourceStoreError) as caught:
                    load_approved_sources(path)
                self.assertEqual(caught.exception.reason, "SOURCE_STORE_PURPOSES_INVALID")

    def test_rejects_record_id_mismatch(self):
        entry = make_entry("synthetic-fixture-001")
        entry["sourceId"] = "other-id"
        path = write_store(self.base, make_store([entry]))
        with self.assertRaises(SourceStoreError) as caught:
            load_approved_sources(path)
        self.assertEqual(caught.exception.reason, "SOURCE_STORE_RECORD_ID_MISMATCH")

    def test_rejects_bad_pin_shapes_and_truncated_hashes(self):
        for pins in (
            [],
            [{"file": "x", "sha256": "abc123", "byteLength": None, "acquiredAt": None}],
            [{"file": "", "sha256": SHA_A, "byteLength": None, "acquiredAt": None}],
            [{"file": "x", "sha256": SHA_A, "byteLength": -1, "acquiredAt": None}],
            [{"file": "x"}],
            [{"file": "x", "sha256": SHA_A, "byteLength": None}],
            [{"file": "x", "sha256": SHA_A, "byteLength": None, "acquiredAt": "2026/12/30"}],
            [{"file": "x", "sha256": SHA_A, "byteLength": None, "acquiredAt": "2026-13-01"}],
        ):
            with self.subTest(pins=pins):
                path = write_store(self.base, make_store([make_entry(pins=pins)]))
                with self.assertRaises(SourceStoreError) as caught:
                    load_approved_sources(path)
                self.assertEqual(caught.exception.reason, "SOURCE_STORE_PINS_INVALID")

    def test_valid_acquisition_date_accepted(self):
        entry = make_entry(
            pins=[{"file": "data/x.parquet", "sha256": SHA_A, "byteLength": None, "acquiredAt": "2026-12-30"}]
        )
        path = write_store(self.base, make_store([entry]))
        loaded = load_approved_sources(path)
        self.assertEqual(
            loaded["synthetic-fixture-001"]["pins"][0]["acquiredAt"], "2026-12-30"
        )

    def test_rejects_unknown_artifact_mode(self):
        for mode in ("caller-mode", None, "payload"):
            with self.subTest(mode=mode):
                path = write_store(self.base, make_store([make_entry(mode=mode)]))
                with self.assertRaises(SourceStoreError) as caught:
                    load_approved_sources(path)
                self.assertEqual(caught.exception.reason, "SOURCE_STORE_MODE_INVALID")

    def test_unapproved_source_lookup_fails_closed(self):
        path = write_store(self.base, make_store([make_entry()]))
        with self.assertRaises(SourceStoreError) as caught:
            get_approved_source("matsda2sh", path)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_APPROVED")
        for bad_id in (None, 42, "Bad ID", "../etc"):
            with self.subTest(bad_id=bad_id):
                with self.assertRaises(SourceStoreError) as caught:
                    get_approved_source(bad_id, path)
                self.assertEqual(caught.exception.reason, "SOURCE_ID_INVALID")

    def test_returned_entry_is_detached_copy(self):
        path = write_store(self.base, make_store([make_entry()]))
        entry = get_approved_source("synthetic-fixture-001", path)
        original = copy.deepcopy(entry)
        entry["record"]["version"] = "tampered"
        entry["approvedPurposes"].append("test_egy")
        self.assertEqual(get_approved_source("synthetic-fixture-001", path), original)

    def test_purpose_role_enforcement_at_lookup_level(self):
        sources = load_approved_sources()
        self.assertEqual(sources["arafacts"]["approvedPurposes"], ["kb"])
        self.assertEqual(sources["afnd"]["approvedPurposes"], ["baseline"])
        # prompt_examples/test_open/test_egy have NO approved store source.
        for entry in sources.values():
            self.assertTrue(set(entry["approvedPurposes"]) <= {"kb", "baseline"})


class PinVerificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def _file(self, name="x.parquet", data=b"payload bytes"):
        path = self.base / name
        path.write_bytes(data)
        return path, data

    def test_matching_pin_passes(self):
        import hashlib

        path, data = self._file()
        pin = {"file": "data/x.parquet", "sha256": hashlib.sha256(data).hexdigest(), "byteLength": len(data)}
        verify_pin_bytes(pin, path)

    def test_tampered_bytes_rejected(self):
        path, _ = self._file()
        with self.assertRaises(SourceStoreError) as caught:
            verify_pin_bytes({"file": "data/x.parquet", "sha256": "b" * 64, "byteLength": None}, path)
        self.assertEqual(caught.exception.reason, "SOURCE_PIN_HASH_MISMATCH")

    def test_length_mismatch_rejected(self):
        path, _ = self._file()
        with self.assertRaises(SourceStoreError) as caught:
            verify_pin_bytes({"file": "data/x.parquet", "sha256": "b" * 64, "byteLength": 99999}, path)
        self.assertEqual(caught.exception.reason, "SOURCE_PIN_LENGTH_MISMATCH")

    def test_wrong_filename_rejected(self):
        path, _ = self._file("other.parquet")
        with self.assertRaises(SourceStoreError) as caught:
            verify_pin_bytes({"file": "data/x.parquet", "sha256": "b" * 64, "byteLength": None}, path)
        self.assertEqual(caught.exception.reason, "SOURCE_PIN_FILE_MISMATCH")

    def test_unreadable_rejected(self):
        with self.assertRaises(SourceStoreError) as caught:
            verify_pin_bytes(
                {"file": "missing.parquet", "sha256": "b" * 64, "byteLength": None},
                self.base / "missing.parquet",
            )
        self.assertEqual(caught.exception.reason, "SOURCE_BYTES_UNREADABLE")


if __name__ == "__main__":
    unittest.main()
