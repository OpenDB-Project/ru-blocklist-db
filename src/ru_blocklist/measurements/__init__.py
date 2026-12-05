"""Measurement adapters must preserve vantage point, protocol and time.

Active requests are deliberately not scheduled until provider terms, quota
and geographic coverage have been reviewed.
"""
from typing import Iterable, Protocol
from ..models import Observation


class MeasurementProvider(Protocol):
    source_id: str

    def observations(self) -> Iterable[Observation]: ...
