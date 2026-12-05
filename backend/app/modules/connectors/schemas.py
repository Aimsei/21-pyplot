"""Schémas Pydantic du domaine connectors (ponts de contact & connecteurs SI)."""

from __future__ import annotations

from pydantic import BaseModel

from app.core.config_runtime import MessagingChannel


class ContactLink(BaseModel):
    channel: MessagingChannel
    label: str
    url: str | None = None
    is_copy_only: bool = False


class ContextualizedContact(BaseModel):
    subject: str
    message: str
    default_channel: MessagingChannel
    links: list[ContactLink]


class InboundConnectorStatus(BaseModel):
    name: str
    enabled: bool
    schedule_cron: str
    mode: str = "passive_interface_stub"
    status: str
