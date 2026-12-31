"""Build local integration executors without external providers."""

from dataclasses import dataclass
from functools import partial
from collections.abc import Callable

from rasid_ai.text_executor import execute_text_analysis
from rasid_ai.link_executor import execute_link_analysis
from rasid_ai.image_executor import execute_image_analysis
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.runtime_ocr import runtime_ocr
from rasid_ai.response_contract import BilingualDraftResponseContract
from rasid_ai.offline_adapters import (
    offline_message,
    offline_links,
    offline_research,
    offline_writer,
    offline_bilingual_writer,
)


@dataclass(frozen=True, repr=False)
class OfflineExecutors:
    text: Callable
    link: Callable
    image: Callable


def build_offline_executors(
    *, contract, token_limit, scrubber=None,
):
    """Share configuration, not request-local analysis state."""
    writer = (
        offline_bilingual_writer
        if isinstance(contract, BilingualDraftResponseContract)
        else offline_writer
    )

    text_options = {
        "contract": contract,
        "scrubber": scrubber,
        "message_agent": offline_message,
        "link_agent": offline_links,
        "research_agent": offline_research,
        "writer_agent": writer,
    }

    return OfflineExecutors(
        text=partial(
            execute_text_analysis,
            **text_options,
            token_limit=token_limit,
        ),
        link=partial(
            execute_link_analysis,
            contract=contract,
            scrubber=scrubber,
            link_agent=offline_links,
            writer_agent=writer,
            token_limit=token_limit,
        ),
        image=partial(
            execute_image_analysis,
            contract=contract,
            ocr=runtime_ocr,
            scrubber=scrubber,
            analyze_text=partial(
                run_text_pipeline,
                **text_options,
            ),
            token_limit=token_limit,
        ),
    )
