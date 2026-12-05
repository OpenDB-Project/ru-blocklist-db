"""Bounded HTTPS downloads with conditional requests and conservative retries."""
import time
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

MAX_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class Download:
    body: bytes | None
    etag: str = ""
    last_modified: str = ""


def retry_delay(value: str, attempt: int) -> float:
    try:
        delay = float(value)
    except ValueError:
        try:
            delay = parsedate_to_datetime(value).timestamp() - time.time()
        except (ValueError, TypeError, OverflowError):
            delay = 2 ** attempt
    return max(0, delay)


def fetch(url: str, etag: str = "", modified: str = "") -> Download:
    if urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    headers = {"User-Agent": "OpenDB-Project/ru-blocklist-db (research feed collector)",
               "Accept-Encoding": "identity"}
    if etag:
        headers["If-None-Match"] = etag
    if modified:
        headers["If-Modified-Since"] = modified
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=30) as response:
                if urlsplit(response.geturl()).scheme != "https":
                    raise ValueError("insecure redirect")
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("feed exceeds size limit")
                return Download(body, response.headers.get("ETag", ""),
                                response.headers.get("Last-Modified", ""))
        except HTTPError as exc:
            if exc.code == 304:
                return Download(None, etag, modified)
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 2:
                raise
            delay = retry_delay(exc.headers.get("Retry-After", ""), attempt)
            if delay > 60:
                raise
            time.sleep(delay)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")
