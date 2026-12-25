"""Coordinate injected OCR and text analysis within one request deadline."""

import asyncio
import math
from dataclasses import dataclass

from rasid_ai.errors import ServiceError
from rasid_ai.orchestrator import PipelineResult
from rasid_ai.response_contract import ResponseContract
from rasid_ai.short_ocr import short_ocr_response
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.writer_assembly import WriterAssembly


@dataclass(frozen=True, repr=False)
class ImagePipelineResult:
    """Keep the internal image response and optional analysis outcomes."""

    response: dict | None
    pipeline: PipelineResult | None

    def __repr__(self):
        return "<ImagePipelineResult content redacted>"


async def run_image_pipeline(
    image,
    *,
    ocr,
    analyze_text,
    contract,
    budget,
    timeout_seconds,
):
    """Run OCR, apply the short-text bypass and analyze readable text.

    The trusted OCR adapter owns image validation and temporary-file cleanup.
    analyze_text receives full raw OCR and must retain the existing PII gates.
    Returned ocrText is internal and capped independently of analysis input.
    """
    if (
        not callable(ocr)
        or not callable(analyze_text)
        or not isinstance(contract, ResponseContract)
        or not isinstance(budget, ScanTokenBudget)
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    error_code = None
    text = None

    try:
        async with asyncio.timeout(timeout_seconds):
            text = await ocr(image, timeout_seconds=timeout_seconds)
    except asyncio.CancelledError:
        raise
    except ServiceError:
        raise
    except TimeoutError:
        error_code = "ai_timeout"
    except Exception:
        error_code = "image_unsupported"

    if error_code is not None:
        raise ServiceError(error_code) from None
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    response = short_ocr_response(text, contract=contract)
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")
    if response is not None:
        return ImagePipelineResult(response, None)

    # Interim H-01 restriction pending shared BD-92 normalization approval.
    # Never forward affected OCR content to the analysis pipeline.
    if "\u200e" in text or "\u200f" in text:
        raise ServiceError("pii_scrub_failed")

    remaining = deadline - loop.time()
    error_code = None
    pipeline = None
    try:
        async with asyncio.timeout(remaining):
            pipeline = await analyze_text(
                text,
                budget=budget,
                timeout_seconds=remaining,
            )
    except asyncio.CancelledError:
        raise
    except TimeoutError:
        error_code = "ai_timeout"

    if error_code is not None:
        raise ServiceError(error_code) from None
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")
    if type(pipeline) is not PipelineResult:
        raise ServiceError("internal_error")

    writer = dict(pipeline.outcomes).get("verdictWriter")
    if writer is None:
        raise ServiceError("internal_error")
    if writer.status != "Succeeded":
        return ImagePipelineResult(None, pipeline)
    if type(writer.value) is not WriterAssembly:
        raise ServiceError("internal_error")

    response = contract.validate(
        {**writer.value.response, "ocrText": text[:20000]},
        input_type="image",
    )
    if response["agents"] != pipeline.agents:
        raise ServiceError("internal_error")
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    return ImagePipelineResult(response, pipeline)
