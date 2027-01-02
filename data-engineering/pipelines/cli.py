"""Standalone DE pipelines CLI (DE-T-070).

Commands:
    verify-manifests --manifests-only --manifest PATH [--manifest PATH ...]
    verify-manifests --verify-data --manifest PATH --data-root PATH --calibration-report PATH
    pii-cases --json [--patterns PATH] [--cases PATH]
    backfill --from YYYY-MM-DD --to YYYY-MM-DD --shorteners PATH --shortener-version VERSION
    manifest-build --purpose P --dataset-version V --source-evidence S --schema-evidence SC --processing-evidence PR --config-evidence CF --data-root PATH --leakage-report-digest SHA --manifest-out PATH [--known-manifest PATH ...]
    restore-verify --manifest PATH --restore-root PATH
    copy-version --manifest PATH --source-root PATH --target-root PATH
    clean --source PATH --purpose P --records PATH [--patterns PATH]
    build-artifact --source-id ID --dataset-path PATH --out-root PATH --manifest-out PATH --dataset-version V --leakage-report-digest SHA [--known-manifest PATH ...]

Exit codes:
    0 = success
    1 = verification failure (non-zero on failure per DE-FR-006)
    2 = usage/input/configuration error
    3 = runtime failure

No network is performed except an explicitly configured SQL Server
connection for `backfill`, which reads RASID_PIPELINES_SQL_CONNECTION from
the environment and never logs its value. `verify-data` obtains the trusted
expected calibration digest only from the Git-tracked approval pin at
`data-engineering/contracts/calibration/approved-calibration.json`; no CLI
digest override is accepted. Every command writes a single content-free JSON
evidence object to stdout and structured logs to stderr.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from pii import cli as pii_cli

from cleaning.pipeline import CleaningPipelineError, clean_records
from cleaning.artifacts import (
    ArtifactBuildError,
    build_cleaned_artifact,
    build_manifest_for_artifact,
    guard_manifest_data_root,
)
from sources.adapters import AdapterError
from sources.store import SourceStoreError
from duplicates.calibration import CalibrationError, evaluate_labeled_pairs
from duplicates.config import (
    AuthoritativeConfigError,
    authoritative_embedding_config,
    authoritative_model_identity,
    authoritative_vector_size,
)

from .backfill import BackfillInputError, parse_iso_date, run_backfill
from .manifest_toolkit import (
    ManifestToolkitError,
    build_manifest,
    copy_version,
    write_manifest,
)
from .manifests import (
    ManifestError,
    ManifestVerificationError,
    verify_manifest_data,
    verify_manifests,
    verify_restore,
)
from .runlog import RunLogger

USAGE = (
    "usage: rasid-pipelines <command> [options]\n"
    "  verify-manifests --manifests-only --manifest PATH [--manifest PATH ...]\n"
    "  verify-manifests --verify-data --manifest PATH --data-root PATH --calibration-report PATH\n"
    "  pii-cases --json [--patterns PATH] [--cases PATH]\n"
    "  backfill --from YYYY-MM-DD --to YYYY-MM-DD --shorteners PATH --shortener-version VERSION\n"
    "  manifest-build ...  (see command help in module docstring)\n"
    "  restore-verify --manifest PATH --restore-root PATH\n"
    "  copy-version --manifest PATH --source-root PATH --target-root PATH\n"
    "  calibration-evaluate --calibration PATH --pairs PATH\n"
    "  clean --source PATH --purpose P --records PATH\n"
    "  build-artifact --source-id ID --dataset-path PATH --out-root PATH --manifest-out PATH --dataset-version V --leakage-report-digest SHA"
)


def _write_json(payload: dict) -> None:
    json.dump(payload, sys.stdout, ensure_ascii=False, sort_keys=True, allow_nan=False)
    sys.stdout.write("\n")


def _parse_verify(args: list[str]) -> dict | None:
    manifests_only = False
    verify_data = False
    manifests: list[str] = []
    data_root: str | None = None
    calibration_report: str | None = None
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--manifests-only":
            manifests_only = True
            i += 1
        elif arg == "--verify-data":
            verify_data = True
            i += 1
        elif arg == "--manifest":
            if i + 1 >= len(args):
                print(f"{USAGE}\nmissing value for --manifest", file=sys.stderr)
                return None
            manifests.append(args[i + 1])
            i += 2
        elif arg == "--data-root":
            if i + 1 >= len(args):
                print(f"{USAGE}\nmissing value for --data-root", file=sys.stderr)
                return None
            if data_root is not None:
                print(f"{USAGE}\nduplicate --data-root", file=sys.stderr)
                return None
            data_root = args[i + 1]
            i += 2
        elif arg == "--calibration-report":
            if i + 1 >= len(args):
                print(f"{USAGE}\nmissing value for --calibration-report", file=sys.stderr)
                return None
            if calibration_report is not None:
                print(f"{USAGE}\nduplicate --calibration-report", file=sys.stderr)
                return None
            calibration_report = args[i + 1]
            i += 2
        else:
            print(f"{USAGE}\nunknown argument: {arg}", file=sys.stderr)
            return None
    if manifests_only == verify_data:
        print(f"{USAGE}\nexactly one of --manifests-only or --verify-data is required", file=sys.stderr)
        return None
    if not manifests:
        print(f"{USAGE}\nat least one --manifest is required", file=sys.stderr)
        return None
    if verify_data and (len(manifests) != 1 or not data_root or not calibration_report):
        print(
            f"{USAGE}\n--verify-data requires one --manifest, --data-root, and --calibration-report",
            file=sys.stderr,
        )
        return None
    if manifests_only and (data_root is not None or calibration_report is not None):
        print(
            f"{USAGE}\n--data-root/--calibration-report are only valid with --verify-data",
            file=sys.stderr,
        )
        return None
    return {
        "manifests_only": manifests_only,
        "verify_data": verify_data,
        "manifests": manifests,
        "data_root": data_root,
        "calibration_report": calibration_report,
    }


def _cmd_verify(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_verify(args)
    if parsed is None:
        return 2
    try:
        if parsed["manifests_only"]:
            evidence = verify_manifests(parsed["manifests"], manifests_only=True)
        else:
            report_doc = None
            if parsed["calibration_report"] is not None:
                try:
                    report_doc = json.loads(
                        Path(parsed["calibration_report"]).read_text(encoding="utf-8")
                    )
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    logger.emit("verify-manifests.failed", reason="CALIBRATION_REPORT_UNREADABLE")
                    print("verification failed: CALIBRATION_REPORT_UNREADABLE", file=sys.stderr)
                    return 1
            try:
                embedding_config = authoritative_embedding_config()
            except AuthoritativeConfigError:
                logger.emit("verify-manifests.failed", reason="AUTHORITATIVE_CONFIG_UNAVAILABLE")
                print("verification failed: AUTHORITATIVE_CONFIG_UNAVAILABLE", file=sys.stderr)
                return 1
            evidence = verify_manifest_data(
                parsed["manifests"][0],
                parsed["data_root"],
                overlap_report=report_doc,
                model_identity=authoritative_model_identity(embedding_config),
                expected_dimension=authoritative_vector_size(embedding_config),
            )
    except (ManifestError, ManifestVerificationError) as exc:
        reason = getattr(exc, "reason", "VERIFICATION_FAILED")
        logger.emit("verify-manifests.failed", reason=reason)
        print(f"verification failed: {reason}", file=sys.stderr)
        return 1
    logger.emit("verify-manifests.ok", mode=evidence.get("mode"))
    _write_json(evidence)
    return 0


def _cmd_pii(args: list[str]) -> int:
    return pii_cli.main(["pii-cases", *args])


def _parse_backfill(args: list[str]) -> dict | None:
    values: dict[str, str] = {}
    i = 0
    flags = ("--from", "--to", "--shorteners", "--shortener-version")
    while i < len(args):
        arg = args[i]
        if arg not in flags:
            print(f"{USAGE}\nunknown argument: {arg}", file=sys.stderr)
            return None
        if i + 1 >= len(args):
            print(f"{USAGE}\nmissing value for {arg}", file=sys.stderr)
            return None
        if arg in values:
            print(f"{USAGE}\nduplicate {arg}", file=sys.stderr)
            return None
        values[arg] = args[i + 1]
        i += 2
    missing = [flag for flag in flags if flag not in values]
    if missing:
        print(f"{USAGE}\nmissing required: {' '.join(missing)}", file=sys.stderr)
        return None
    return values


def _cmd_backfill(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_backfill(args)
    if parsed is None:
        return 2
    try:
        from_day = parse_iso_date(parsed["--from"], "from")
        to_day = parse_iso_date(parsed["--to"], "to")
    except BackfillInputError as exc:
        logger.emit("backfill.failed", reason=exc.reason)
        print(f"invalid input: {exc.reason}", file=sys.stderr)
        return 2

    connection_string = os.environ.get("RASID_PIPELINES_SQL_CONNECTION")
    if not connection_string:
        logger.emit("backfill.failed", reason="SQL_CONNECTION_NOT_CONFIGURED")
        print("configuration error: RASID_PIPELINES_SQL_CONNECTION is not set", file=sys.stderr)
        return 2

    try:
        from trends.sql_repository import SqlTrendRepository

        repository = SqlTrendRepository.from_connection_string(connection_string)
        evidence = run_backfill(
            repository,
            from_day,
            to_day,
            parsed["--shorteners"],
            parsed["--shortener-version"],
        )
    except BackfillInputError as exc:
        logger.emit("backfill.failed", reason=exc.reason)
        print(f"backfill failed: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:  # no row content or connection string in diagnostics
        logger.emit("backfill.failed", reason="RUNTIME_ERROR", errorType=type(exc).__name__)
        print(f"runtime error: {type(exc).__name__}", file=sys.stderr)
        return 3

    logger.emit(
        "backfill.ok",
        fromDay=evidence["fromDay"],
        toDay=evidence["toDay"],
        shortenerVersion=evidence["shortenerVersion"],
    )
    _write_json(evidence)
    return 0


def _parse_flags(
    args: list[str],
    required: tuple[str, ...],
    *,
    repeatable: tuple[str, ...] = (),
) -> dict[str, str | list[str]] | None:
    allowed = set(required) | set(repeatable)
    values: dict[str, str | list[str]] = {}
    i = 0
    while i < len(args):
        flag = args[i]
        if flag not in allowed:
            print(f"{USAGE}\nunknown argument: {flag}", file=sys.stderr)
            return None
        if i + 1 >= len(args):
            print(f"{USAGE}\nmissing value for {flag}", file=sys.stderr)
            return None
        value = args[i + 1]
        if flag in repeatable:
            values.setdefault(flag, []).append(value)
        else:
            if flag in values:
                print(f"{USAGE}\nduplicate {flag}", file=sys.stderr)
                return None
            values[flag] = value
        i += 2
    missing = [flag for flag in required if flag not in values]
    if missing:
        print(f"{USAGE}\nmissing required: {' '.join(missing)}", file=sys.stderr)
        return None
    return values


def _cmd_manifest_build(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(
        args,
        (
            "--purpose",
            "--dataset-version",
            "--source-evidence",
            "--schema-evidence",
            "--processing-evidence",
            "--config-evidence",
            "--data-root",
            "--leakage-report-digest",
            "--manifest-out",
        ),
        repeatable=("--known-manifest",),
    )
    if parsed is None:
        return 2
    try:
        guard_manifest_data_root(parsed["--data-root"])
    except ArtifactBuildError as exc:
        logger.emit("manifest-build.failed", reason=exc.reason)
        print(f"manifest build failed: {exc.reason}", file=sys.stderr)
        return 1
    try:
        doc = build_manifest(
            purpose=parsed["--purpose"],
            dataset_version=parsed["--dataset-version"],
            evidence={
                "source": parsed["--source-evidence"],
                "schema": parsed["--schema-evidence"],
                "processing": parsed["--processing-evidence"],
                "config": parsed["--config-evidence"],
            },
            data_root=parsed["--data-root"],
            leakage_report_digest=parsed["--leakage-report-digest"],
        )
        evidence = write_manifest(
            doc,
            parsed["--manifest-out"],
            known_manifest_paths=parsed.get("--known-manifest", []),
        )
    except (ManifestToolkitError, ManifestError, ManifestVerificationError) as exc:
        reason = getattr(exc, "reason", "MANIFEST_BUILD_FAILED")
        logger.emit("manifest-build.failed", reason=reason)
        print(f"manifest build failed: {reason}", file=sys.stderr)
        return 1
    logger.emit("manifest-build.ok", versions=evidence["versions"])
    _write_json(evidence)
    return 0


def _cmd_restore_verify(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(args, ("--manifest", "--restore-root"))
    if parsed is None:
        return 2
    try:
        evidence = verify_restore(parsed["--manifest"], parsed["--restore-root"])
    except (ManifestError, ManifestVerificationError) as exc:
        reason = getattr(exc, "reason", "RESTORE_VERIFY_FAILED")
        logger.emit("restore-verify.failed", reason=reason)
        print(f"restore verification failed: {reason}", file=sys.stderr)
        return 1
    logger.emit("restore-verify.ok", fileCount=evidence["fileCount"])
    _write_json(evidence)
    return 0


def _cmd_copy_version(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(args, ("--manifest", "--source-root", "--target-root"))
    if parsed is None:
        return 2
    try:
        evidence = copy_version(
            manifest_path=parsed["--manifest"],
            source_root=parsed["--source-root"],
            target_root=parsed["--target-root"],
        )
    except (ManifestToolkitError, ManifestError, ManifestVerificationError) as exc:
        reason = getattr(exc, "reason", "COPY_VERSION_FAILED")
        logger.emit("copy-version.failed", reason=reason)
        print(f"copy failed: {reason}", file=sys.stderr)
        return 1
    logger.emit("copy-version.ok", fileCount=evidence["fileCount"])
    _write_json(evidence)
    return 0


def _cmd_calibration_evaluate(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(args, ("--calibration", "--pairs"))
    if parsed is None:
        return 2
    try:
        calibration = json.loads(Path(parsed["--calibration"]).read_text(encoding="utf-8"))
        pairs = json.loads(Path(parsed["--pairs"]).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        logger.emit("calibration-evaluate.failed", reason="INPUT_UNREADABLE")
        print("calibration input error: INPUT_UNREADABLE", file=sys.stderr)
        return 2
    try:
        embedding_config = authoritative_embedding_config()
    except AuthoritativeConfigError:
        logger.emit("calibration-evaluate.failed", reason="AUTHORITATIVE_CONFIG_UNAVAILABLE")
        print("calibration error: AUTHORITATIVE_CONFIG_UNAVAILABLE", file=sys.stderr)
        return 1
    model_identity = authoritative_model_identity(embedding_config)
    expected_dimension = authoritative_vector_size(embedding_config)
    try:
        report = evaluate_labeled_pairs(
            pairs,
            calibration,
            model_identity=model_identity,
            expected_dimension=expected_dimension,
        )
    except CalibrationError as exc:
        logger.emit("calibration-evaluate.failed", reason="CALIBRATION_INVALID")
        print("calibration error: CALIBRATION_INVALID", file=sys.stderr)
        return 1
    logger.emit(
        "calibration-evaluate.ok",
        status=report["status"],
        pairCount=report["pairCount"],
        recall=report["recall"],
    )
    _write_json(report)
    return 0


def _cmd_clean(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(args, ("--source", "--purpose", "--records"), repeatable=("--patterns",))
    if parsed is None:
        return 2
    if "--patterns" in parsed and len(parsed["--patterns"]) != 1:
        print(f"{USAGE}\n--patterns may be supplied at most once", file=sys.stderr)
        return 2
    try:
        source = json.loads(Path(parsed["--source"]).read_text(encoding="utf-8"))
        records = json.loads(Path(parsed["--records"]).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        logger.emit("clean.failed", reason="CLEAN_INPUT_UNREADABLE")
        print("clean input error: CLEAN_INPUT_UNREADABLE", file=sys.stderr)
        return 2
    pattern_set = None
    if "--patterns" in parsed:
        from pii.loader import load_patterns

        try:
            pattern_set = load_patterns(parsed["--patterns"][0])
        except Exception:
            logger.emit("clean.failed", reason="PATTERNS_UNREADABLE")
            print("clean input error: PATTERNS_UNREADABLE", file=sys.stderr)
            return 2
    try:
        result = clean_records(
            source,
            records,
            purpose=parsed["--purpose"],
            pattern_set=pattern_set,
        )
    except CleaningPipelineError as exc:
        logger.emit("clean.failed", reason=exc.reason)
        print(f"cleaning failed: {exc.reason}", file=sys.stderr)
        return 1
    logger.emit(
        "clean.ok",
        purpose=result.quality_report.get("purpose"),
        acceptedCount=result.quality_report.get("acceptedCount"),
        rejectedCount=result.quality_report.get("rejectedCount"),
    )
    # Content-free stdout invariant: cleaned payloads are never printed.
    # They remain available in-process through the typed CleaningResult
    # returned by clean_records; no output file is written by this command.
    _write_json(
        {
            "qualityReport": result.quality_report,
            "lineage": result.lineage,
        }
    )
    return 0


def _cmd_build_artifact(args: list[str], logger: RunLogger) -> int:
    parsed = _parse_flags(
        args, ("--source-id", "--dataset-path", "--out-root", "--manifest-out", "--dataset-version", "--leakage-report-digest"),
        repeatable=("--known-manifest",),
    )
    if parsed is None:
        return 2
    try:
        # Trusted chain, same process: committed store -> pin verify ->
        # adapter -> clean_records -> artifact. The store path is never
        # caller-supplied here; --purpose does not exist (purpose comes
        # from the committed approved roles).
        summary = build_cleaned_artifact(
            parsed["--source-id"],
            parsed["--dataset-path"],
            parsed["--out-root"],
        )
        from sources.registry import load_current_patterns_version

        evidence = build_manifest_for_artifact(
            summary,
            parsed["--manifest-out"],
            dataset_version=parsed["--dataset-version"],
            leakage_report_digest=parsed["--leakage-report-digest"],
            patterns_version=load_current_patterns_version(),
            known_manifest_paths=parsed.get("--known-manifest", []),
        )
    except (SourceStoreError, AdapterError, ArtifactBuildError, CleaningPipelineError) as exc:
        reason = getattr(exc, "reason", "BUILD_FAILED")
        logger.emit("build-artifact.failed", reason=reason)
        print(f"build failed: {reason}", file=sys.stderr)
        return 1
    except (ManifestToolkitError, ManifestError, ManifestVerificationError) as exc:
        reason = getattr(exc, "reason", "MANIFEST_BUILD_FAILED")
        logger.emit("build-artifact.failed", reason=reason)
        print(f"build failed: {reason}", file=sys.stderr)
        return 1
    logger.emit("build-artifact.ok", sourceId=summary["sourceId"], recordCount=summary["recordCount"])
    _write_json({"build": summary, "manifest": evidence})
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError, ValueError):
            pass

    logger = RunLogger(sys.stderr)
    args = argv[1:]
    if not args:
        print(USAGE, file=sys.stderr)
        return 2
    command, rest = args[0], args[1:]
    if command == "verify-manifests":
        return _cmd_verify(rest, logger)
    if command == "pii-cases":
        return _cmd_pii(rest)
    if command == "backfill":
        return _cmd_backfill(rest, logger)
    if command == "manifest-build":
        return _cmd_manifest_build(rest, logger)
    if command == "restore-verify":
        return _cmd_restore_verify(rest, logger)
    if command == "copy-version":
        return _cmd_copy_version(rest, logger)
    if command == "calibration-evaluate":
        return _cmd_calibration_evaluate(rest, logger)
    if command == "clean":
        return _cmd_clean(rest, logger)
    if command == "build-artifact":
        return _cmd_build_artifact(rest, logger)
    print(f"{USAGE}\nunknown command: {command}", file=sys.stderr)
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
