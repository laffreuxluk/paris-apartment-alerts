"""Socle commun des sources : session HTTP avec retries et timeout."""
import logging

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .. import config
from ..models import Listing

log = logging.getLogger(__name__)


def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update(
        {
            "User-Agent": config.USER_AGENT,
            "Accept-Language": "fr-FR,fr;q=0.9",
        }
    )
    return session


class BaseSource:
    name = "base"

    def __init__(self):
        self.session = make_session()

    def fetch(self) -> list[Listing]:
        """Retourne les annonces brutes (le filtrage strict est fait en aval)."""
        raise NotImplementedError
