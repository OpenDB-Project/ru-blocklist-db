"""Independent passive adapters implement this contract."""
from typing import Iterable, Protocol
from ..models import Observation


class Crawler(Protocol):
    source_id: str

    def crawl(self) -> Iterable[Observation]: ...
