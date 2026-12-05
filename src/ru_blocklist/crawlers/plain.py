"""Plain-text feed parser; no DNS queries or target requests."""
from dataclasses import dataclass

from ..normalizers import Target, normalize


@dataclass(frozen=True)
class Feed:
    id: str
    source: str
    url: str
    format: str
    evidence: str
    status: str
    archive_at: int | None = None


def parse(body: bytes, fmt: str) -> list[Target]:
    if fmt in {"json_domain", "json_ip", "registry_gzip"}:
        from .registry import parse_registry

        return parse_registry(body, fmt)
    if fmt not in {"domain", "url", "ip", "ipv4", "ipv6"}:
        raise ValueError(f"unsupported feed format {fmt}")
    found = {}
    for number, line in enumerate(body.decode("utf-8-sig").splitlines(), 1):
        value = line.strip()
        if not value or value.startswith("#"):
            continue
        try:
            if fmt in ("ip", "ipv4", "ipv6"):
                kind = "network" if "/" in value else "range" if "-" in value else "ip"
                target = normalize(kind, value)
                if fmt != "ip" and target.family != int(fmt[-1]):
                    raise ValueError("unexpected address family")
            elif fmt == "domain":
                target = normalize("domain_mask" if value.startswith("*.") else "domain", value)
            else:
                target = normalize("url", value)
        except (ValueError, UnicodeError) as exc:
            raise ValueError(f"invalid record at line {number}: {exc}") from exc
        found[(target.kind, target.value)] = target
    if not found:
        raise ValueError("empty feed; refusing to replace last good state")
    return [found[key] for key in sorted(found)]
