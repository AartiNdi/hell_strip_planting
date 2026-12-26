"""Screen scientific names against both accepted Texas invasive plant lists."""

import re
from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from typing import Protocol
from urllib.parse import quote, urljoin, urlsplit

from pydantic import BaseModel, Field

from hell_strip_planting.plants.http import CachedHttp, PlantUpstreamError

TDA_URL = "https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants"
TISI_URL = "https://tsusinvasives.org/database/invasive-plants.html"
TDA_SOURCE = "Texas Department of Agriculture"
TISI_SOURCE = "Texas Invasive Species Institute"

TaxonKey = tuple[str, str | None]


def taxon_key(name: str) -> TaxonKey | None:
    """Extract a genus/species key, or a genus-wide key for a listed spp. group."""
    if "×" in name or re.search(r"\s[xX]\s", name):
        return None
    match = re.match(r"^([A-Z][a-z-]+)\s+([a-z][a-z-]*)(?=\s|\.|$)", name.strip())
    if not match:
        return None
    genus, species = match.groups()
    return genus.casefold(), None if species in {"sp", "spp"} else species.casefold()


@dataclass(frozen=True)
class InvasiveList:
    source_name: str
    source_url: str
    revision: str
    taxa: frozenset[TaxonKey]

    def contains(self, key: TaxonKey) -> bool:
        genus, _ = key
        return key in self.taxa or (genus, None) in self.taxa


class InvasiveSource(Protocol):
    def load(self) -> InvasiveList: ...


def _listed_taxa(names: list[str]) -> frozenset[TaxonKey]:
    keys = [taxon_key(name) for name in names]
    if not keys or any(key is None for key in keys):
        raise ValueError("Missing or unrecognized scientific names in invasive list.")
    return frozenset(key for key in keys if key is not None)


class _PageLinks(HTMLParser):
    """Capture headings and links in document order, including nested text."""

    def __init__(self, data: bytes) -> None:
        super().__init__(convert_charrefs=True)
        self.events: list[tuple[str, str, str]] = []
        self._heading: str | None = None
        self._heading_text: list[str] = []
        self._href: str | None = None
        self._link_text: list[str] = []
        self.feed(data.decode("utf-8"))
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._heading = tag
            self._heading_text = []
        if tag == "a":
            self._href = dict(attrs).get("href") or ""
            self._link_text = []

    def handle_data(self, data: str) -> None:
        if self._heading is not None:
            self._heading_text.append(data)
        if self._href is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.events.append(
                ("link", " ".join("".join(self._link_text).split()), self._href)
            )
            self._href = None
        if tag == self._heading:
            self.events.append(
                ("heading", " ".join("".join(self._heading_text).split()), "")
            )
            self._heading = None


def _tda_pdf_link(data: bytes) -> str:
    links = [
        urljoin(TDA_URL, href)
        for kind, label, href in _PageLinks(data).events
        if kind == "link"
        and label.strip("() ").casefold() == "click here to view the list"
    ]
    if len(links) != 1:
        raise ValueError("Official TDA list link was not found uniquely.")
    url = urlsplit(links[0])
    if (
        url.scheme != "https"
        or url.hostname not in {"texasagriculture.gov", "www.texasagriculture.gov"}
        or not url.path.casefold().endswith(".pdf")
    ):
        raise ValueError("Official TDA list link changed format or host.")
    # The published href may contain literal spaces and non-ASCII characters.
    return url._replace(
        path=quote(url.path, safe="/%"),
        query=quote(url.query, safe="%=&+"),
        fragment="",
    ).geturl()


class TdaSnapshot(BaseModel):
    source_url: str
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    scientific_names: list[str] = Field(min_length=1)


class TexasDepartmentOfAgriculture:
    """Use the transcribed official PDF only when the published bytes match."""

    def __init__(self, http: CachedHttp, snapshot: Path | None = None) -> None:
        self._http = http
        self._snapshot = snapshot or Path(__file__).with_name("tda_list.json")

    def load(self) -> InvasiveList:
        try:
            snapshot = TdaSnapshot.model_validate_json(self._snapshot.read_bytes())
            taxa = _listed_taxa(snapshot.scientific_names)
        except (OSError, ValueError) as error:
            raise PlantUpstreamError("tda_list", "snapshot_invalid") from error
        try:
            url = self._http.get(TDA_URL, _tda_pdf_link, "tda_list")
        except PlantUpstreamError as error:
            reason = (
                "list_link_invalid"
                if isinstance(error.__cause__, ValueError)
                else "list_page_unavailable"
            )
            raise PlantUpstreamError("tda_list", reason) from error

        def verify(data: bytes) -> str:
            digest = sha256(data).hexdigest()
            if not data.startswith(b"%PDF-") or digest != snapshot.sha256:
                raise ValueError("TDA PDF changed; the transcription requires review.")
            return digest

        try:
            revision = self._http.get(url, verify, "tda_list")
        except PlantUpstreamError as error:
            reason = (
                "pdf_changed_or_invalid"
                if isinstance(error.__cause__, ValueError)
                else "pdf_unavailable"
            )
            raise PlantUpstreamError("tda_list", reason) from error
        return InvasiveList(TDA_SOURCE, url, revision, taxa)


def _tisi_list(data: bytes) -> InvasiveList:
    """Parse the scientific names in the Institute's bounded list section."""
    started = False
    names: list[str] = []
    for kind, label, _ in _PageLinks(data).events:
        if kind == "heading" and label.casefold() == "invasive plants":
            started = True
        elif started and kind == "link":
            if "back to invasive species database" in label.casefold():
                return InvasiveList(
                    TISI_SOURCE, TISI_URL, sha256(data).hexdigest(), _listed_taxa(names)
                )
            match = re.search(r"\(([^()]+)\)\s*$", label)
            if not match:
                raise ValueError("Unexpected invasive plant entry format.")
            names.append(match.group(1))
    raise ValueError("The invasive plant list section was incomplete.")


class TexasInvasiveSpeciesInstitute:
    """Fetch and parse the Institute's published invasive plant index."""

    def __init__(self, http: CachedHttp) -> None:
        self._http = http

    def load(self) -> InvasiveList:
        return self._http.get(TISI_URL, _tisi_list, "tisi_list")
