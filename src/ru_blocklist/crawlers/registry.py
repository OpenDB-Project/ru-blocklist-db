"""Registry list and bounded compressed CSV readers."""
import csv
import gzip
import io
import json

from ..normalizers import Target, normalize

MAX_UNCOMPRESSED = 512 * 1024 * 1024


def _ip(value: str) -> Target:
    kind = "network" if "/" in value else "range" if "-" in value else "ip"
    return normalize(kind, value)


def _domain(value: str) -> Target:
    return normalize("domain_mask" if value.startswith("*.") else "domain", value)


def _json_targets(body: bytes, fmt: str) -> list[Target]:
    payload = json.loads(body)
    if isinstance(payload, dict) and all(k.isdecimal() for k in payload):
        payload = list(payload.values())
    if not isinstance(payload, list) or not all(isinstance(v, str) for v in payload):
        raise ValueError("expected a list of strings from registry API")
    parser = _domain if fmt == "json_domain" else _ip
    return [parser(v.strip()) for v in payload]


def _csv_targets(body: bytes) -> list[Target]:
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as archive:
            raw = archive.read(MAX_UNCOMPRESSED + 1)
    except (OSError, EOFError) as exc:
        raise ValueError("invalid or truncated gzip registry archive") from exc
    if len(raw) > MAX_UNCOMPRESSED:
        raise ValueError("uncompressed registry exceeds size limit")
    found = {}
    for number, row in enumerate(csv.reader(io.StringIO(raw.decode("cp1251")), delimiter=";"), 1):
        if not row or not any(row):
            continue
        if number == 1 and row[0].strip().lower() in {"ip", "ips", "ip addresses", "ip-адреса"}:
            continue
        if len(row) != 6:
            raise ValueError(f"unexpected registry row width at {number}")
        for value, parser in zip(row[:3], (_ip, _domain, lambda v: normalize("url", v)), strict=True):
            for item in value.split("|"):
                item = item.strip()
                if item:
                    target = parser(item)
                    found[(target.kind, target.value)] = target
    return list(found.values())


def parse_registry(body: bytes, fmt: str) -> list[Target]:
    targets = _csv_targets(body) if fmt == "registry_gzip" else _json_targets(body, fmt)
    unique = {(target.kind, target.value): target for target in targets}
    if not unique:
        raise ValueError("empty registry; refusing to replace last good state")
    return [unique[key] for key in sorted(unique)]
