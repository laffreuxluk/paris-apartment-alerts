"""Critères de recherche et configuration globale."""
import os

# --- Budget & surface ---
MAX_PRICE = 1200          # € charges comprises
MIN_SURFACE = 18          # m²
IDEAL_SURFACE = (20, 25)  # m², pour le badge "surface idéale"

# --- Zones cibles : code postal -> priorité ---
# P1 = haute, P2 = moyenne, ALT = alternatives proches
ZONES = {
    "75009": "P1", "75017": "P1",
    "75001": "P2", "75002": "P2", "75003": "P2", "75004": "P2",
    "75005": "P2", "75006": "P2", "75007": "P2", "75008": "P2",
    "75016": "P2", "75116": "P2",
    "92200": "ALT",  # Neuilly-sur-Seine
    "92300": "ALT",  # Levallois-Perret
    "92110": "ALT",  # Clichy
}

PRIORITY_LABELS = {
    "P1": "🔥 ZONE PRIORITAIRE",
    "P2": "⭐ Zone recherchée",
    "ALT": "Zone alternative",
}
PRIORITY_COLORS = {"P1": "#d92d20", "P2": "#b54708", "ALT": "#475467"}

# --- Disponibilité cible : fin août / début septembre 2026 ---
# On ne REJETTE jamais sur ce critère (rarement structuré dans les annonces) :
# on ajoute un badge quand le texte le mentionne explicitement.
AVAILABILITY_KEYWORDS = (
    r"ao[uû]t|septembre|sept\.?\s?2026|01/09|1er septembre|fin ao[uû]t|rentr[ée]e",
)

# --- Sources actives (séparées par des virgules) ---
# bienici + pap : fiables en gratuit. seloger + logicimmo : best-effort,
# protégés par DataDome -> souvent bloqués depuis GitHub Actions.
ENABLED_SOURCES = [
    s.strip()
    for s in os.getenv("ENABLED_SOURCES", "bienici,pap").split(",")
    if s.strip()
]

# --- Email ---
ALERT_RECIPIENT = os.getenv("ALERT_RECIPIENT", "")  # défini via secret GitHub
EMAIL_USER = os.getenv("EMAIL_USER", "")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

FOOTER_NOTE = (
    "Garants: Oui (Parents) | Date d'entrée: Fin Août / Début Septembre 2026"
)

# --- Divers ---
STATE_FILE = os.getenv("STATE_FILE", "data/seen_listings.json")
DRY_RUN = os.getenv("DRY_RUN", "").lower() in ("1", "true", "yes")
HTTP_TIMEOUT = 15  # secondes
MAX_STATE_ENTRIES = 5000
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
