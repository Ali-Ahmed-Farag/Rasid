"""Build response sources from caller-supplied retrieved evidence only."""

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract


USER_REPORTS_TITLE = "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"


def build_sources(
    contract: ResponseContract,
    retrieved_evidence: list[dict],
    selected_indices: list[int],
    *,
    user_reports_title: str | None = None,
) -> list[dict]:
    """Select trusted evidence descriptors, preserving order and deduplicating.

    The retrieval/feed adapters must supply the evidence list. Never populate
    it from LLM-proposed sources. Indices are internal implementation values,
    not additions to the public response contract.

    UserReports uses the approved fixed Arabic title.
    """
    failed = False
    result = []
    try:
        if type(retrieved_evidence) is not list or type(selected_indices) is not list:
            raise ValueError("Invalid evidence selection.")

        seen = set()
        for index in selected_indices:
            if type(index) is not int or not 0 <= index < len(retrieved_evidence):
                raise ValueError("Unknown evidence selection.")

            evidence = retrieved_evidence[index]
            if type(evidence) is not dict:
                raise ValueError("Invalid evidence descriptor.")

            source = {
                "type": evidence["type"],
                "title": evidence["title"],
                "url": evidence["url"],
            }
            if source["type"] == "UserReports":
                if (
                    user_reports_title is not None
                    and user_reports_title != USER_REPORTS_TITLE
                ):
                    raise ValueError("Invalid UserReports title override.")
                source["title"] = USER_REPORTS_TITLE

            source = contract.validate_source(source)
            key = (source["type"], source["url"] or source["title"])
            if key in seen:
                continue
            seen.add(key)
            result.append(source)

    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result[:8]
