"""Strict target normalization. Never infer IP restrictions from domain records."""
from dataclasses import dataclass
from ipaddress import ip_address, ip_network
from urllib.parse import urlsplit, urlunsplit

import idna


@dataclass(frozen=True)
class Target:
    kind: str
    value: str
    family: int = 0
    start: bytes | None = None
    end: bytes | None = None
    prefix: int | None = None


def domain(value: str) -> str:
    return idna.encode(value.removesuffix("."), uts46=True, std3_rules=True).decode().lower()


def normalize(kind: str, value: str) -> Target:
    value = value.strip()
    if not value:
        raise ValueError("empty target")
    if kind == "domain":
        return Target(kind, domain(value))
    if kind == "domain_mask":
        if not value.startswith("*."):
            raise ValueError("only explicit subdomain wildcard supported")
        return Target(kind, "*." + domain(value[2:]))
    if kind == "ip":
        if "%" in value:
            raise ValueError("scoped IP addresses are unsupported")
        addr = ip_address(value)
        return Target(kind, str(addr), addr.version, addr.packed, addr.packed)
    if kind == "network":
        if "%" in value:
            raise ValueError("scoped networks are unsupported")
        net = ip_network(value, strict=True)
        return Target(kind, str(net), net.version, net.network_address.packed,
                      net.broadcast_address.packed, net.prefixlen)
    if kind == "range":
        first, last = map(ip_address, value.split("-", 1))
        if first.version != last.version or first > last or "%" in value:
            raise ValueError("invalid IP range")
        return Target(kind, f"{first}-{last}", first.version, first.packed, last.packed)
    if kind == "url":
        if any(ord(c) < 33 or ord(c) == 127 for c in value):
            raise ValueError("URL contains whitespace or control characters")
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
            raise ValueError("expected HTTP(S) URL without credentials")
        host = parts.hostname
        try:
            ip = ip_address(host)
            if "%" in host:
                raise ValueError("scoped IPv6 is unsupported")
            host = f"[{ip}]" if ip.version == 6 else str(ip)
        except ValueError:
            host = domain(host)
        port = parts.port
        if port is not None and (parts.scheme, port) not in (("http", 80), ("https", 443)):
            host += f":{port}"
        return Target(kind, urlunsplit((parts.scheme, host, parts.path or "/", parts.query, "")))
    raise ValueError(f"unknown target kind: {kind}")
