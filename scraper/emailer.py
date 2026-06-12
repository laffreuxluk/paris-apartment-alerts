"""Construction et envoi de l'email HTML d'alerte (Gmail SMTP)."""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

from . import config
from .filters import sort_key
from .models import Listing

log = logging.getLogger(__name__)


def _card(l: Listing) -> str:
    badge_color = config.PRIORITY_COLORS.get(l.priority, "#475467")
    badge_label = config.PRIORITY_LABELS.get(l.priority, l.priority)
    flags_html = "".join(
        f'<span style="display:inline-block;background:#ecfdf3;color:#067647;'
        f'border-radius:12px;padding:2px 10px;font-size:12px;margin:2px 4px 2px 0;">'
        f"{escape(f)}</span>"
        for f in l.flags
    )
    img_html = (
        f'<img src="{escape(l.image_url)}" alt="" width="100%" '
        f'style="border-radius:8px 8px 0 0;max-height:220px;object-fit:cover;">'
        if l.image_url
        else ""
    )
    location = f"{escape(l.city)} ({escape(l.postal_code)})" if l.city else escape(l.postal_code)
    surface = f"{l.surface:.0f} m²" if l.surface else "? m²"
    price = f"{l.price:.0f} € CC" if l.price else "? €"

    return f"""
    <div style="background:#ffffff;border:1px solid #eaecf0;border-radius:8px;
                margin:0 0 16px 0;overflow:hidden;">
      {img_html}
      <div style="padding:16px;">
        <span style="display:inline-block;background:{badge_color};color:#fff;
                     border-radius:12px;padding:3px 12px;font-size:12px;
                     font-weight:700;letter-spacing:.3px;">{badge_label}</span>
        <h2 style="margin:10px 0 4px 0;font-size:17px;color:#101828;">
          {escape(l.title)}
        </h2>
        <p style="margin:4px 0 8px 0;font-size:15px;color:#344054;">
          <strong style="font-size:18px;color:#101828;">{price}</strong>
          &nbsp;·&nbsp; {surface} &nbsp;·&nbsp; 📍 {location}
          &nbsp;·&nbsp; <span style="color:#667085;">{escape(l.source)}</span>
        </p>
        <div>{flags_html}</div>
        <a href="{escape(l.url)}"
           style="display:block;background:#d92d20;color:#ffffff;text-align:center;
                  text-decoration:none;font-weight:700;font-size:15px;
                  padding:13px 0;border-radius:8px;margin-top:12px;">
          POSTULER IMMÉDIATEMENT →
        </a>
      </div>
    </div>"""


def build_html(listings: list[Listing]) -> str:
    cards = "".join(_card(l) for l in sorted(listings, key=sort_key))
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f2f4f7;
             font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;">
  <div style="max-width:600px;margin:0 auto;padding:20px 12px;">
    <h1 style="font-size:20px;color:#101828;margin:0 0 4px 0;">
      🏠 {len(listings)} nouvelle{'s' if len(listings) > 1 else ''} annonce{'s' if len(listings) > 1 else ''} !
    </h1>
    <p style="color:#475467;font-size:13px;margin:0 0 16px 0;">
      Studio/T1 meublé · ≤ {config.MAX_PRICE} € CC · ≥ {config.MIN_SURFACE} m² — sois le premier à postuler ⚡
    </p>
    {cards}
    <p style="text-align:center;color:#667085;font-size:12px;
              border-top:1px solid #eaecf0;padding-top:14px;margin-top:8px;">
      💪 {escape(config.FOOTER_NOTE)}
    </p>
  </div>
</body></html>"""


def send(listings: list[Listing]) -> None:
    if not listings:
        return
    if config.DRY_RUN:
        log.info("DRY_RUN: email non envoyé (%d annonces)", len(listings))
        return
    if not config.EMAIL_USER or not config.EMAIL_APP_PASSWORD or not config.ALERT_RECIPIENT:
        raise RuntimeError("EMAIL_USER / EMAIL_APP_PASSWORD / ALERT_RECIPIENT manquants")

    p1 = sum(1 for l in listings if l.priority == "P1")
    subject = (
        f"{'🔥 ' if p1 else ''}🏠 {len(listings)} nouvelle(s) annonce(s) "
        f"Paris{' — dont ' + str(p1) + ' en zone prioritaire !' if p1 else ''}"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.EMAIL_USER
    msg["To"] = config.ALERT_RECIPIENT
    plain = "\n".join(
        f"- {l.title} | {l.price}€ | {l.surface}m² | {l.postal_code} | {l.url}"
        for l in listings
    )
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(build_html(listings), "html", "utf-8"))

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as smtp:
        smtp.starttls()
        smtp.login(config.EMAIL_USER, config.EMAIL_APP_PASSWORD)
        smtp.send_message(msg)
    log.info("Email envoyé à %s (%d annonces)", config.ALERT_RECIPIENT, len(listings))
