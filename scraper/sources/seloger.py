"""SeLoger — BEST-EFFORT, désactivé par défaut.

SeLoger (et Logic-Immo, même groupe) est protégé par DataDome : les IP de
datacenter (GitHub Actions) sont presque toujours bloquées (403). On tente
quand même la page de résultats et on extrait le JSON embarqué si elle
passe ; sinon on logge et on continue sans bloquer le run.

Pour une couverture fiable de SeLoger il faudrait un proxy résidentiel
(payant) ou un navigateur piloté — hors périmètre "100% gratuit".
"""
import json
import logging
import re

from .. import config
from ..models import Listing
from .base import BaseSource

log = logging.getLogger(__name__)

SEARCH_URL = (
    "https://www.seloger.com/list.htm?projects=1&types=1&natures=1,4"
    "&places=[{{ci:750109}},{{ci:750117}}]&price=NaN/1200&surface=18/NaN"
    "&furnished=1&qsVersion=1.0"
)
_JSONLD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>', re.DOTALL
)


class SeLogerSource(BaseSource):
    name = "seloger"

    def fetch(self) -> list[Listing]:
        try:
            resp = self.session.get(SEARCH_URL, timeout=config.HTTP_TIMEOUT)
            if resp.status_code == 403:
                log.warning("seloger: 403 DataDome — source indisponible depuis cette IP")
                return []
            resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            log.warning("seloger: échec requête: %s", exc)
            return []

        listings: list[Listing] = []
        for block in _JSONLD_RE.findall(resp.text):
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") not in ("Apartment", "Product", "Offer"):
                    continue
                offer = item.get("offers", {}) or {}
                address = item.get("address", {}) or {}
                url = item.get("url", "")
                if not url:
                    continue
                surface_raw = (item.get("floorSize", {}) or {}).get("value")
                listings.append(
                    Listing(
                        id=url.rstrip("/").rsplit("/", 1)[-1],
                        source=self.name,
                        title=item.get("name", "Annonce SeLoger")[:140],
                        url=url,
                        price=offer.get("price"),
                        surface=float(surface_raw) if surface_raw else None,
                        furnished=None,
                        postal_code=str(address.get("postalCode") or ""),
                        city=address.get("addressLocality") or "",
                        description=(item.get("description") or "")[:500],
                        image_url=item.get("image") or "",
                    )
                )
        log.info("seloger: %d annonces récupérées", len(listings))
        return listings
