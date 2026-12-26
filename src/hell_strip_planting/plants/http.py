"""Bounded HTTP access and short-lived provider response caching."""

from collections import OrderedDict
from collections.abc import Callable
from http.client import HTTPException
from threading import Lock
from time import monotonic
from urllib.request import Request, urlopen

MAX_RESPONSE_BYTES = 8 * 1024 * 1024


class PlantUpstreamError(Exception):
    """A required plant-data source could not be checked."""

    def __init__(self, stage: str, reason: str | None = None) -> None:
        self.stage = stage
        self.reason = reason
        super().__init__(f"Plant data source failed: {stage}.")


class PlantCoverageError(Exception):
    """The selected location is outside the supported plant-data coverage."""


def fetch_bytes(url: str) -> bytes:
    """Fetch a bounded public response using the Python standard library."""
    request = Request(url, headers={"User-Agent": "HellStripIdentifier/0.1"})
    with urlopen(request, timeout=10) as response:
        data = response.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ValueError("Provider response exceeded the size limit.")
    return data


class CachedHttp:
    """Cache only successfully parsed provider responses, with bounded expiry."""

    def __init__(
        self,
        fetch: Callable[[str], bytes] = fetch_bytes,
        *,
        ttl_seconds: float = 3600,
        max_entries: int = 512,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._fetch = fetch
        self._ttl = ttl_seconds
        self._max_entries = max_entries
        self._clock = clock
        self._entries: OrderedDict[str, tuple[float, bytes]] = OrderedDict()
        self._lock = Lock()

    def get[T](self, url: str, parse: Callable[[bytes], T], stage: str) -> T:
        """Read and validate a response; do not reuse expired or failed data."""
        with self._lock:
            try:
                cached = self._entries.get(url)
                if cached is not None and cached[0] > self._clock():
                    self._entries.move_to_end(url)
                    return parse(cached[1])
                self._entries.pop(url, None)
                data = self._fetch(url)
                value = parse(data)
            except (OSError, HTTPException, ValueError) as error:
                self._entries.pop(url, None)
                raise PlantUpstreamError(stage) from error
            self._entries[url] = (self._clock() + self._ttl, data)
            if len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
            return value
