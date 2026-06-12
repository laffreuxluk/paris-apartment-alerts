"""Persistance des annonces déjà envoyées (anti-doublons).

Simple fichier JSON commité dans le repo par le workflow GitHub Actions :
zéro dépendance externe, gratuit, auditable dans l'historique git.
"""
import json
import logging
import os
from datetime import datetime, timezone

from . import config

log = logging.getLogger(__name__)


def load() -> dict:
    if not os.path.exists(config.STATE_FILE):
        return {}
    try:
        with open(config.STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        log.warning("Etat illisible (%s), repart de zéro", exc)
        return {}


def save(state: dict) -> None:
    # Borne la taille : garde les entrées les plus récentes
    if len(state) > config.MAX_STATE_ENTRIES:
        items = sorted(
            state.items(), key=lambda kv: kv[1].get("first_seen", ""), reverse=True
        )[: config.MAX_STATE_ENTRIES]
        state = dict(items)
    os.makedirs(os.path.dirname(config.STATE_FILE) or ".", exist_ok=True)
    with open(config.STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)


def is_seen(state: dict, key: str) -> bool:
    return key in state


def mark_seen(state: dict, key: str, title: str) -> None:
    state[key] = {
        "first_seen": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "title": title[:120],
    }
