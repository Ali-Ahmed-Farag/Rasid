"""Compare single and bilingual pipelines using synthetic offline inputs."""

import argparse
import asyncio
import json
import platform
import time
from functools import partial
from pathlib import Path

from rasid_ai.analysis_bridge import extract_pipeline_response
from rasid_ai.benchmark_metrics import (
    MODES,
    ROUTES,
    ScanMeasurement,
    summarize_scans,
)
from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.link_pipeline import run_link_pipeline
from rasid_ai.llm_adapter import ProviderReply
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.message_prompt import load_message_prompt
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)
from rasid_ai.verdict_writer import (
    write_bilingual_verdict,
    write_verdict,
)
from rasid_ai.writer_prompt import load_writer_prompt


ROOT = Path(__file__).resolve().parents[1]

TEXT = "رسالة تجريبية للتحقق من صحة المعلومات"
URL = "https://example.org/fictional"
OCR_TEXT = "نص تجريبي مستخرج من صورة"

AR_SUMMARY = "الأدلة المتاحة مش كفاية للحكم."
EN_SUMMARY = "The available evidence is insufficient."


def synthetic_token_count(text):
    """Use UTF-8 bytes as synthetic units, not real tokenizer usage."""
    return len(text.encode("utf-8"))


class MeasuringOfflineClient:
    """Return scripted replies and retain only numeric counters."""

    def __init__(self, payload):
        self._reply = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
        )
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    async def complete(self, *, text, max_output_tokens):
        self.calls += 1

        input_tokens = synthetic_token_count(text)
        output_tokens = synthetic_token_count(self._reply)

        self.input_tokens += input_tokens
        self.output_tokens += output_tokens

        return ProviderReply(
            self._reply,
            input_tokens,
            output_tokens,
        )


def make_contract(mode):
    if mode == "single":
        return ResponseContract(ROOT / "openapi.yaml")

    if mode == "bilingual":
        return BilingualDraftResponseContract(
            ROOT / "drafts/1.1.0-draft/openapi.yaml"
        )

    raise ValueError("Invalid benchmark mode.")


def make_writer_payload(mode):
    summary = AR_SUMMARY

    if mode == "bilingual":
        summary = {
            "ar": AR_SUMMARY,
            "en": EN_SUMMARY,
        }

    return {
        "verdict": "Unsure",
        "category": None,
        "confidence": 0.5,
        "summary": summary,
        "reasons": [],
    }


async def offline_links(
    *, input_url, extracted_links, timeout_seconds
):
    """Avoid all network and Threat Feed operations."""
    status = (
        "Failed" if input_url or extracted_links
        else "Skipped"
    )

    return LinkAnalysis(status, [], [])


async def offline_research(claims, *, timeout_seconds):
    """Do not invent retrieval evidence."""
    return FactResearchResult("Skipped", [], [])


async def offline_ocr(image, *, timeout_seconds):
    """Return synthetic OCR text without invoking an OCR engine."""
    return OCR_TEXT


def outcome_from_error(error):
    if isinstance(error, TokenBudgetExceeded):
        return "budget_exhausted"

    if isinstance(error, InvalidModelOutput):
        return "invalid_response"

    if isinstance(error, ServiceError):
        return {
            "ai_timeout": "timeout",
            "pii_scrub_failed": "privacy_failure",
        }.get(error.code, "failed")

    return "failed"


async def measure_scan(
    route,
    mode,
    *,
    contract,
    budget_limit,
    timeout_seconds,
):
    if route not in ROUTES or mode not in MODES:
        raise ValueError("Invalid benchmark group.")

    budget = ScanTokenBudget(budget_limit)

    message_client = MeasuringOfflineClient({
        "claims": [],
        "links": [],
        "entities": [],
    })

    writer_client = MeasuringOfflineClient(
        make_writer_payload(mode)
    )

    common = {
        "scrubber": lambda text: text,
        "count_input_tokens": synthetic_token_count,
        "max_output_tokens": 1024,
        "max_retries": 0,
        "retryable_codes": frozenset(),
    }

    message = partial(
        analyze_message,
        phone_extractor=lambda text: [],
        client=message_client,
        prompt=load_message_prompt(
            ROOT / "prompts/message-analyzer/v2.txt"
        ),
        **common,
    )

    if mode == "single":
        writer_function = write_verdict
        prompt_options = {
            "prompt": load_writer_prompt(
                ROOT / "prompts/verdict-writer/v1.txt"
            )
        }
    else:
        writer_function = write_bilingual_verdict
        prompt_options = {
            "prompt_path": (
                ROOT
                / "prompts/verdict-writer/v2-bilingual-draft.txt"
            )
        }

    async def writer(
        content=None,
        *,
        input_url=None,
        extracted,
        link_analysis,
        research=None,
        agents,
        budget,
        timeout_seconds,
    ):
        input_type = (
            "link" if input_url is not None else "text"
        )

        if input_type == "link":
            content = "فحص رابط تجريبي."

        if research is None:
            research = FactResearchResult(
                "Skipped", [], []
            )

        return await writer_function(
            content,
            fields={
                "extracted": extracted,
                "agents": agents,
                "ocrText": None,
            },
            input_type=input_type,
            evidence_is_sufficient=(
                lambda evidence, verdict: False
            ),
            reason_is_supported=(
                lambda reason, evidence: False
            ),
            contract=contract,
            research=research,
            client=writer_client,
            budget=budget,
            timeout_seconds=timeout_seconds,
            max_evidence=3,
            **prompt_options,
            **common,
        )

    async def analyze_text(
        content, *, budget, timeout_seconds
    ):
        return await run_text_pipeline(
            content,
            contract=contract,
            message_agent=message,
            link_agent=offline_links,
            research_agent=offline_research,
            writer_agent=writer,
            budget=budget,
            timeout_seconds=timeout_seconds,
        )

    outcome = "failed"
    response = None
    pipeline = None

    started = time.perf_counter()

    try:
        if route == "text":
            pipeline = await analyze_text(
                TEXT,
                budget=budget,
                timeout_seconds=timeout_seconds,
            )

        elif route == "link":
            pipeline = await run_link_pipeline(
                URL,
                contract=contract,
                link_agent=offline_links,
                writer_agent=writer,
                budget=budget,
                timeout_seconds=timeout_seconds,
            )

        else:
            result = await run_image_pipeline(
                b"fictional-image",
                ocr=offline_ocr,
                analyze_text=analyze_text,
                contract=contract,
                budget=budget,
                timeout_seconds=timeout_seconds,
            )

            pipeline = result.pipeline
            response = result.response

        if pipeline is not None:
            writer_outcome = dict(
                pipeline.outcomes
            )["verdictWriter"]

            if writer_outcome.status not in (
                "Succeeded", "Skipped"
            ):
                response = None
                outcome = (
                    "timeout"
                    if writer_outcome.error_code == "ai_timeout"
                    else "failed"
                )

            elif route != "image":
                response = extract_pipeline_response(
                    pipeline,
                    contract=contract,
                    input_type=route,
                )

            if (
                writer_outcome.status == "Skipped"
                and response is not None
            ):
                if (
                    response["agents"]["verdictWriter"] != "Skipped"
                    or response["verdict"] != "Unsure"
                    or response["category"] is not None
                    or response["confidence"] != 0
                    or response["reasons"]
                    or response["sources"]
                ):
                    raise InvalidModelOutput()

        if response is not None:
            try:
                contract.validate(
                    response,
                    input_type=route,
                )
            except ServiceError:
                outcome = "invalid_response"
            else:
                outcome = "success"

    except (ServiceError, TokenBudgetExceeded) as error:
        outcome = outcome_from_error(error)

    elapsed = time.perf_counter() - started

    return ScanMeasurement(
        route=route,
        mode=mode,
        latency_seconds=elapsed,
        outcome=outcome,
        contract_valid=(outcome == "success"),
        input_tokens=(
            message_client.input_tokens
            + writer_client.input_tokens
        ),
        output_tokens=(
            message_client.output_tokens
            + writer_client.output_tokens
        ),
        charged_tokens=budget.charged,
        provider_calls=(
            message_client.calls + writer_client.calls
        ),
    )


async def run_benchmark(
    *,
    runs,
    warmup,
    budget_limit,
    timeout_seconds,
):
    contracts = {
        mode: make_contract(mode)
        for mode in MODES
    }

    groups = {
        (route, mode): []
        for route in ROUTES
        for mode in MODES
    }

    for route in ROUTES:
        for index in range(warmup + runs):

            # Alternate order to reduce systematic ordering bias.
            modes = (
                MODES if index % 2 == 0
                else tuple(reversed(MODES))
            )

            for mode in modes:
                measurement = await measure_scan(
                    route,
                    mode,
                    contract=contracts[mode],
                    budget_limit=budget_limit,
                    timeout_seconds=timeout_seconds,
                )

                if index >= warmup:
                    groups[(route, mode)].append(
                        measurement
                    )

    return {
        "benchmark": "rasid-bilingual-offline",
        "measurement_status": "provisional",
        "provider": "scripted-offline",
        "token_unit": "synthetic-utf8-byte",
        "real_provider_token_usage": False,
        "real_ocr": False,
        "real_embeddings": False,
        "real_network": False,
        "semantic_quality_evaluated": False,
        "production_acceptance": False,
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "configuration": {
            "runs_per_group": runs,
            "warmup_per_group": warmup,
            "synthetic_budget_limit": budget_limit,
            "timeout_seconds": timeout_seconds,
            "retries": 0,
        },
        "contracts": {
            "single": "1.0.0",
            "bilingual": "1.1.0-draft",
        },
        "groups": [
            summarize_scans(rows)
            for rows in groups.values()
        ],
    }


def main():
    parser = argparse.ArgumentParser(
        description="Run the offline bilingual benchmark."
    )

    parser.add_argument(
        "--runs", type=int, default=20
    )
    parser.add_argument(
        "--warmup", type=int, default=3
    )
    parser.add_argument(
        "--budget", type=int, default=20000
    )
    parser.add_argument(
        "--timeout", type=float, default=5
    )

    args = parser.parse_args()

    if not (
        1 <= args.runs <= 1000
        and 0 <= args.warmup <= 100
        and args.budget > 0
        and 0 < args.timeout <= 60
    ):
        parser.error("Invalid benchmark configuration.")

    report = asyncio.run(run_benchmark(
        runs=args.runs,
        warmup=args.warmup,
        budget_limit=args.budget,
        timeout_seconds=args.timeout,
    ))

    print(json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    ))


if __name__ == "__main__":
    main()
