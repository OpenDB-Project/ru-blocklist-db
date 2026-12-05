"""Common crawler / measurement contract."""
from dataclasses import dataclass
from typing import Literal

EvidenceKind = Literal["registry", "measurement", "community", "infrastructure", "dns_association"]


@dataclass(frozen=True)
class Observation:
    source: str
    external_id: str
    target_kind: str
    target: str
    evidence_kind: EvidenceKind
    status: str
    observed_at: int
    country: str = ""
    region: str = ""
    city: str = ""
    asn: int = 0
    provider: str = ""
    access_type: str = ""
    scope: str = "unknown"
    mechanism: str = "unknown"
    protocol: str = ""
    expires_at: int | None = None
    reference: str = ""
