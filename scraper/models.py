"""Modèle d'annonce normalisé, commun à toutes les sources."""
from dataclasses import dataclass, field


@dataclass
class Listing:
    id: str                      # identifiant stable côté source
    source: str                  # bienici / pap / seloger / logicimmo
    title: str
    url: str
    price: float | None = None   # € CC quand la source le précise
    surface: float | None = None # m²
    rooms: int | None = None
    furnished: bool | None = None  # None = non précisé par la source
    postal_code: str = ""
    city: str = ""
    description: str = ""
    image_url: str = ""
    published: str = ""          # date de publication si dispo (ISO)

    # Renseignés par le filtre
    priority: str = ""           # P1 / P2 / ALT
    flags: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        """Clé de déduplication globale."""
        return f"{self.source}:{self.id}"
