"""Independent passive adapters implement this contract."""
from collections.abc import Iterable
from typing import Protocol

from ..models import Observation


class Crawler(Protocol):
    source_id: str

    def crawl(self) -> Iterable[Observation]: ...
