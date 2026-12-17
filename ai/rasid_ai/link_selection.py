"""Select bounded link checks and minimize URL indicators offline."""

from urllib.parse import urlsplit, urlunsplit

from rasid_ai.errors import ServiceError
from rasid_ai.extracted_links import normalize_links


def select_links(
    *,
    input_url: str | None,
    extracted_links: list[str],
) -> list[str]:
    """Prioritize the input URL, then first-appearance extracted links.

    This does not authorize fetching. H-05 must validate every fetch.
    Credentials are forbidden on the original input URL.
    """
    failed = False
    result = None
    try:
        if type(extracted_links) is not list:
            raise ValueError("Invalid extracted links.")

        values = []
        if input_url is not None:
            if not isinstance(input_url, str):
                raise ValueError("Invalid input URL.")
            parsed = urlsplit(input_url)
            if parsed.username is not None or parsed.password is not None:
                raise ValueError("Input URL credentials are forbidden.")
            values.append(input_url)

        values.extend(extracted_links)
        result = normalize_links(values)[:3]
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result


def normalize_feed_url(value: str) -> str:
    """Remove userinfo/query/fragment for the URL-indicator option in IC-04.

    This is not registered-domain extraction. Provider selection, indicator
    adequacy and privacy approval remain required before external use.
    """
    failed = False
    result = None
    try:
        normalized = normalize_links([value])[0]
        parsed = urlsplit(normalized)
        result = urlunsplit((
            parsed.scheme, parsed.netloc, parsed.path, "", "",
        ))
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result
