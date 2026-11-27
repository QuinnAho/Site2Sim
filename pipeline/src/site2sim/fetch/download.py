"""service calls with the standard library: a generic client name, a timeout, a few tries."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from site2sim.fetch import FetchError
from site2sim.fetch.tuning import HTTP_BACKOFF_S, HTTP_TIMEOUT_S, HTTP_TRIES, USER_AGENT


def _retryable(e: Exception) -> bool:
    # a 4xx means the request is wrong, asking again will not help. 429 is the exception
    if isinstance(e, urllib.error.HTTPError):
        return e.code == 429 or e.code >= 500
    return isinstance(e, urllib.error.URLError | TimeoutError | ConnectionError)


def get_bytes(
    url: str,
    *,
    tries: int = HTTP_TRIES,
    backoff_s: float = HTTP_BACKOFF_S,
    timeout_s: float = HTTP_TIMEOUT_S,
    opener=urllib.request.urlopen,
    sleep=time.sleep,
) -> bytes:
    """the body of a GET. opener and sleep are swappable so the retry rule tests offline."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last: Exception | None = None
    for n in range(tries):
        if n:
            sleep(backoff_s * 2 ** (n - 1))
        try:
            with opener(req, timeout=timeout_s) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - sorted by _retryable below
            if not _retryable(e):
                raise FetchError(f"GET {url} failed: {e}") from e
            last = e
    raise FetchError(f"GET {url} failed after {tries} tries: {last}")


def get_json(url: str, **kw) -> dict:
    body = get_bytes(url, **kw)
    try:
        return json.loads(body)
    except json.JSONDecodeError as e:
        raise FetchError(f"GET {url} did not return json: {body[:120]!r}") from e
