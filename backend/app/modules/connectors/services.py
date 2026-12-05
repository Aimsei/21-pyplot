"""Services du domaine connectors — canaux de messagerie sortants (templates de contact)."""

from __future__ import annotations

from app.core.config_runtime import RuntimeConfig, UrgencyLevel


def build_contact_href(
    rcfg: RuntimeConfig,
    *,
    target_email: str,
    target_name: str,
    requester_name: str,
    question_text: str,
    urgency_level: UrgencyLevel,
) -> str:
    """Construit un lien de contact selon le canal par défaut configuré (mailto fallback)."""
    channel = rcfg.connectors.messaging.default_channel
    subject = f"[Expert Finder] Question de {requester_name}"
    if urgency_level != "normal":
        subject = f"[{urgency_level.upper()}] {subject}"
    body = f"Bonjour {target_name},\n\n{requester_name} a une question :\n{question_text}\n"
    if channel == "mailto":
        from urllib.parse import quote

        return f"mailto:{target_email}?subject={quote(subject)}&body={quote(body)}"
    # copy / teams / slack... : fallback mailto (les autres canaux nécessitent une config externe)
    from urllib.parse import quote

    return f"mailto:{target_email}?subject={quote(subject)}&body={quote(body)}"
