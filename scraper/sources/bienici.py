"""Bien'ici — agrégateur majeur, API JSON interne accessible sans navigateur.

Stratégie : on résout dynamiquement les zoneIds via leur endpoint de
suggestion (robuste aux changements d'identifiants internes), puis on
interroge realEstateAds.json trié par date de publication.
"""
import json
import logging
from urllib.parse import quote

from .. import config
from ..models import Listing
from .base import BaseSource

log = logging.getLogger(__name__)

SUGGEST_URL = "https://res.bienici.com/suggest.json?q={query}"
ADS_URL = "https://www.bienici.com/realEstateAds.json?filters={filters}"

# Une requête par groupe de zones pour limiter le volume
ZONE_QUERIES = ["Paris", "Neuilly-sur-Seine", "Levallois-Perret", "Clichy 92110"]


class BienIciSource(BaseSource):
    name = "bienici"

    def _resolve_zone_ids(self, query: str) -> list[str]:
        try:
            resp = self.session.get(
                SUGGEST_URL.format(query=quote(query)), timeout=config.HTTP_TIMEOUT
            )
            resp.raise_for_status()
            suggestions = resp.json()
            for s in suggestions:
                ids = s.get("zoneIds") or []
                if ids:
                    return ids
        except Exception as exc:  # noqa: BLE001 - source best-effort
            log.warning("bienici: résolution zone '%s' impossible: %s", query, exc)
        return []

    def fetch(self) -> list[Listing]:
        zone_ids: list[str] = []
        for q in ZONE_QUERIES:
            zone_ids.extend(self._resolve_zone_ids(q))
        if not zone_ids:
            log.error("bienici: aucune zone résolue, source ignorée")
            return []

        filters = {
            "size": 100,
            "from": 0,
            "filterType": "rent",
            "propertyType": ["flat"],
            "maxPrice": config.MAX_PRICE,
            "minArea": config.MIN_SURFACE,
            "maxRooms": 1,
            "isFurnished": True,
            "page": 1,
            "sortBy": "publicationDate",
            "sortOrder": "desc",
            "onTheMarket": [True],
            "zoneIdsByTypes": {"zoneIds": zone_ids},
        }
        url = ADS_URL.format(filters=quote(json.dumps(filters, separators=(",", ":"))))
        resp = self.session.get(url, timeout=config.HTTP_TIMEOUT)
        resp.raise_for_status()
        ads = resp.json().get("realEstateAds", [])

        listings = []
        for ad in ads:
            try:
                photos = ad.get("photos") or []
                listings.append(
                    Listing(
                        id=str(ad.get("id", "")),
                        source=self.name,
                        title=ad.get("title")
                        or f"{ad.get('propertyType', 'Appartement')} "
                        f"{ad.get('roomsQuantity', 1)}p - {ad.get('city', '')}",
                        url=f"https://www.bienici.com/annonce/{ad.get('id', '')}",
                        price=ad.get("price"),
                        surface=ad.get("surfaceArea"),
                        rooms=ad.get("roomsQuantity"),
                        furnished=ad.get("isFurnished"),
                        postal_code=str(ad.get("postalCode") or ""),
                        city=ad.get("city") or "",
                        description=(ad.get("description") or "")[:1000],
                        image_url=(photos[0].get("url", "") if photos else ""),
                        published=ad.get("publicationDate") or "",
                    )
                )
            except Exception as exc:  # noqa: BLE001
                log.warning("bienici: annonce illisible ignorée: %s", exc)
        log.info("bienici: %d annonces récupérées", len(listings))
        return listings
