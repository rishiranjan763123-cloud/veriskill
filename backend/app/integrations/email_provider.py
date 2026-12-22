import smtplib
from email.message import EmailMessage
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("email")
template_env = Environment(
    loader=FileSystemLoader(str(Path(__file__).resolve().parent.parent / "templates")),
    autoescape=select_autoescape(["html"]),
)


def render_email(template: str, **ctx) -> str:
    return template_env.get_template(template).render(**ctx)


def send_email(to: str, subject: str, html: str) -> bool:
    """Sends through SMTP when configured; otherwise logs the message (development)."""
    s = get_settings()
    if not s.smtp_host:
        logger.info("EMAIL (not sent, SMTP unset) to=%s subject=%s", to, subject)
        return True
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.smtp_from, to, subject
    msg.set_content("This message needs an HTML-capable email client.")
    msg.add_alternative(html, subtype="html")
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
            smtp.starttls()
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password or "")
            smtp.send_message(msg)
        return True
    except Exception as exc:  # never break a request because email failed
        logger.error("Email send failed to=%s: %s", to, exc)
        return False
