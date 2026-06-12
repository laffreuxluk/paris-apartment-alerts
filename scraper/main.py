"""Point d'entrée : scan -> filtre -> dédoublonnage -> email -> état.

Conçu pour tourner en < 1 min sur GitHub Actions. Chaque source est
isolée : un échec (site bloqué, layout modifié) n'empêche jamais les
autres sources ni l'envoi de l'alerte.
"""
import logging
import sys

from . import config, emailer, state
from .filters import matches
from .sources import SOURCES

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("main")


def run() -> int:
    log.info(
        "Scan démarré — sources=%s, dry_run=%s", config.ENABLED_SOURCES, config.DRY_RUN
    )
    seen = state.load()

    candidates = []
    for name in config.ENABLED_SOURCES:
        source_cls = SOURCES.get(name)
        if source_cls is None:
            log.warning("Source inconnue ignorée: %s", name)
            continue
        try:
            candidates.extend(source_cls().fetch())
        except Exception:  # noqa: BLE001 - une source ne doit jamais tout casser
            log.exception("Source %s en échec, on continue", name)

    fresh = []
    for listing in candidates:
        if state.is_seen(seen, listing.key):
            continue
        if not matches(listing):
            continue
        # Dédoublonnage intra-run (même bien remonté par 2 requêtes)
        if any(listing.key == f.key for f in fresh):
            continue
        fresh.append(listing)

    log.info(
        "%d annonces récupérées, %d nouvelles après filtres", len(candidates), len(fresh)
    )

    if fresh:
        try:
            emailer.send(fresh)
        except Exception:
            log.exception("Envoi email en échec — annonces NON marquées comme vues")
            return 1
        if config.DRY_RUN:
            log.info("DRY_RUN: état non modifié")
            return 0
        for listing in fresh:
            state.mark_seen(seen, listing.key, listing.title)
        state.save(seen)
        log.info("Etat sauvegardé (%d entrées)", len(seen))
    else:
        log.info("Rien de neuf.")
    return 0


if __name__ == "__main__":
    sys.exit(run())
