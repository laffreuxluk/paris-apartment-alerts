"""Application des critères de recherche sur une annonce normalisée."""
import re

from . import config
from .models import Listing

_FURNISHED_RE = re.compile(r"meubl[ée]", re.IGNORECASE)
_AVAILABILITY_RE = re.compile("|".join(config.AVAILABILITY_KEYWORDS), re.IGNORECASE)
_STUDIO_RE = re.compile(r"\bstudio\b|\bT1\b|\bF1\b", re.IGNORECASE)


def matches(listing: Listing) -> bool:
    """Retourne True si l'annonce passe TOUS les critères stricts.

    Effet de bord : renseigne listing.priority et listing.flags.
    """
    text = f"{listing.title} {listing.description}"

    # Budget — obligatoire et connu
    if listing.price is None or listing.price > config.MAX_PRICE:
        return False

    # Surface — obligatoire et connue
    if listing.surface is None or listing.surface < config.MIN_SURFACE:
        return False

    # Studio / T1 : rooms <= 1 quand structuré, sinon mots-clés
    if listing.rooms is not None:
        if listing.rooms > 1:
            return False
    elif not _STUDIO_RE.search(text):
        return False

    # Meublé OBLIGATOIRE : champ structuré, sinon mention explicite
    if listing.furnished is False:
        return False
    if listing.furnished is None and not _FURNISHED_RE.search(text):
        return False

    # Zone géographique
    priority = config.ZONES.get(listing.postal_code)
    if priority is None:
        return False
    listing.priority = priority

    # Badges informatifs (jamais éliminatoires)
    lo, hi = config.IDEAL_SURFACE
    if lo <= listing.surface <= hi:
        listing.flags.append("Surface idéale")
    if _AVAILABILITY_RE.search(text):
        listing.flags.append("Dispo fin août / sept. mentionnée")

    return True


def sort_key(listing: Listing) -> tuple:
    """P1 d'abord, puis P2, puis ALT ; à priorité égale, le moins cher."""
    order = {"P1": 0, "P2": 1, "ALT": 2}
    return (order.get(listing.priority, 9), listing.price or 0)
