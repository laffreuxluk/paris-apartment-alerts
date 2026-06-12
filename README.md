# 🏠 Paris Apartment Alerts

Scanner d'annonces de location à Paris (studio/T1 meublé, ≤ 1 200 € CC, ≥ 18 m²)
avec alerte email immédiate. 100 % gratuit : GitHub Actions + Gmail SMTP,
état anti-doublons stocké dans le repo. Aucun serveur à maintenir.

## Architecture

```
GitHub Actions (cron */10 min)
  └─ python -m scraper.main          (~30-60 s par run)
       ├─ sources/bienici.py   ← API JSON interne (fiable)
       ├─ sources/pap.py       ← HTML léger, pas d'anti-bot (fiable)
       ├─ sources/seloger.py   ← best-effort, DataDome (désactivé par défaut)
       ├─ filters.py           ← critères stricts + priorités P1/P2/ALT
       ├─ state.py             ← data/seen_listings.json (commité par l'Action)
       └─ emailer.py           ← email HTML responsive via Gmail SMTP
```

**Choix assumés**
- *Pas de Playwright/Selenium* : trop lent, trop lourd, et inutile pour
  Bien'ici/PAP. SeLoger & Logic-Immo (même groupe, même plateforme) sont
  derrière DataDome : illusoire depuis des IP GitHub sans proxy payant —
  implémenté en best-effort, activable via `ENABLED_SOURCES`.
- *Filtrage en 2 couches* : les requêtes pré-filtrent côté site (meublé,
  budget, surface), puis `filters.py` revalide TOUT côté client — un
  changement de comportement d'un site ne peut pas faire passer une fausse
  annonce.
- *L'email n'est jamais "perdu"* : une annonce n'est marquée comme vue
  qu'APRÈS envoi réussi de l'email.

## Déploiement (10 minutes)

### 1. Créer le repo GitHub
```bash
cd paris-apartment-alerts
git init && git add -A && git commit -m "feat: apartment alerts system"
gh repo create paris-apartment-alerts --public --source=. --push
```
> **Public** = minutes Actions illimitées → cron toutes les 10 min OK.
> **Privé** = 2 000 min/mois → passe le cron à `*/30` dans
> `.github/workflows/scrape.yml`.

### 2. Créer un App Password Gmail
1. Le compte Gmail **expéditeur** doit avoir la validation en 2 étapes activée.
2. Va sur https://myaccount.google.com/apppasswords → crée un mot de passe
   d'application « Mail ».

### 3. Configurer les secrets du repo
GitHub → repo → *Settings* → *Secrets and variables* → *Actions* :

| Secret | Valeur |
|---|---|
| `EMAIL_USER` | l'adresse Gmail expéditrice |
| `EMAIL_APP_PASSWORD` | l'app password créé à l'étape 2 |
| `ALERT_RECIPIENT` | adresse email destinataire des alertes |

*(Optionnel)* Variable `ENABLED_SOURCES` (onglet *Variables*) :
`bienici,pap,seloger` pour tenter SeLoger aussi.

### 4. Activer et tester
- Onglet **Actions** → activer les workflows → « Scan appartements Paris »
  → **Run workflow** (test manuel immédiat).
- Le premier run envoie toutes les annonces actuellement en ligne qui
  matchent (normal) ; les suivants n'envoient que les nouveautés.

### Test en local
```bash
pip install -r requirements.txt
pytest                                   # tests unitaires (filtres + état)
DRY_RUN=1 python -m scraper.main         # scan réel sans envoi d'email
```

## Limites connues (honnêteté > marketing)
- **SeLoger / Logic-Immo** : bloqués par DataDome depuis les IP datacenter.
  La couverture Bien'ici (qui agrège beaucoup d'agences) + PAP (particuliers)
  capte l'essentiel du marché accessible gratuitement.
- **Cron GitHub** : l'intervalle réel peut glisser de quelques minutes aux
  heures de pointe. Pour du < 5 min garanti, il faudrait un VPS (payant).
- **Repos publics inactifs** : GitHub désactive les crons après 60 jours sans
  commit — le commit automatique de l'état par le bot suffit à l'éviter tant
  qu'il y a des annonces ; sinon, un push manuel de temps en temps.
- **Disponibilité (fin août/sept. 2026)** : rarement structurée dans les
  annonces → badge informatif quand le texte la mentionne, jamais un filtre
  éliminatoire (tu ne rateras rien à cause de ça).
- Scraping léger et espacé pour rester respectueux des sites (usage personnel).
