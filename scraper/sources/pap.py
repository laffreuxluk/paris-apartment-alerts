"""PAP (De Particulier à Particulier) — pas de DataDome, HTML léger.

Stratégie : page de résultats construite par slug (location + meublé +
budget + surface), parsing défensif des cartes d'annonces. Les sélecteurs
HTML peuvent évoluer : tout échec de parsing est loggé, jamais bloquant.
"""
import logging
import re

from bs4 import BeautifulSoup

from .. import config
from ..models import Listing
from .base import BaseSource

log = logging.getLogger(__name__)

SEARCH_URLS = [
    # Paris entier — le filtrage par arrondissement est fait en aval
    "https://www.pap.fr/annonce/location-appartement-meuble-paris-75-g439"
    "-jusqu-a-1200-euros-a-partir-de-18-m2",
    # Proche banlieue ciblée
    "https://www.pap.fr/annonce/location-appartement-meuble-neuilly-sur-seine-92200-g43447"
    "-jusqu-a-1200-euros-a-partir-de-18-m2",
    "https://www.pap.fr/annonce/location-appartement-meuble-levallois-perret-92300-g43436"
    "-jusqu-a-1200-euros-a-partir-de-18-m2",
    "https://www.pap.fr/annonce/location-appartement-meuble-clichy-92110-g43383"
    "-jusqu-a-1200-euros-a-partir-de-18-m2",
]

_PRICE_RE = re.compile(r"([\d][\d\s. \xa0]*)\s*€")
_SURFACE_RE = re.compile(r"([\d]+(?:[.,]\d+)?)\s*m[²2]")
_POSTAL_RE = re.compile(r"\b(75\d{3}|92\d{3})\b")
_AD_HREF_RE = re.compile(r"/annonces/.+-r\d", re.IGNORECASE)
_AD_ID_RE = re.compile(r"-(r\d+)(?:$|\?)")


def _to_float(raw: str) -> float | None:
    cleaned = re.sub(r"[\s. \xa0]", "", raw).replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


class PapSource(BaseSource):
    name = "pap"

    def _parse_page(self, html: str) -> list[Listing]:
        soup = BeautifulSoup(html, "html.parser")
        listings: list[Listing] = []
        seen_ids: set[str] = set()

        for link in soup.find_all("a", href=_AD_HREF_RE):
            href = link.get("href", "")
            id_match = _AD_ID_RE.search(href)
            if not id_match:
                continue
            ad_id = id_match.group(1)
            if ad_id in seen_ids:
                continue

            # La carte = le bloc parent le plus proche contenant prix + texte
            card = link
            for _ in range(4):
                if card.parent is None:
                    break
                card = card.parent
                if _PRICE_RE.search(card.get_text(" ", strip=True)):
                    break
            text = card.get_text(" ", strip=True)

            price_m = _PRICE_RE.search(text)
            surface_m = _SURFACE_RE.search(text)
            postal_m = _POSTAL_RE.search(text)
            title = link.get_text(" ", strip=True) or "Annonce PAP"

            seen_ids.add(ad_id)
            listings.append(
                Listing(
                    id=ad_id,
                    source=self.name,
                    title=title[:140],
                    url=href if href.startswith("http") else f"https://www.pap.fr{href}",
                    price=_to_float(price_m.group(1)) if price_m else None,
                    surface=_to_float(surface_m.group(1)) if surface_m else None,
                    rooms=None,          # déduit des mots-clés par le filtre
                    furnished=True,      # la recherche est déjà "meublé"
                    postal_code=postal_m.group(1) if postal_m else "",
                    city="",
                    description=text[:500],
                )
            )
        return listings

    def fetch(self) -> list[Listing]:
        listings: list[Listing] = []
        for url in SEARCH_URLS:
            try:
                resp = self.session.get(url, timeout=config.HTTP_TIMEOUT)
                resp.raise_for_status()
                page_listings = self._parse_page(resp.text)
                if not page_listings:
                    log.warning("pap: 0 annonce parsée sur %s (layout modifié ?)", url)
                listings.extend(page_listings)
            except Exception as exc:  # noqa: BLE001 - best-effort par URL
                log.warning("pap: échec sur %s: %s", url, exc)
        log.info("pap: %d annonces récupérées", len(listings))
        return listings
