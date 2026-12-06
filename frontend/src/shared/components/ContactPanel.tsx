import { useState } from "react";
import { useClipboard } from "../hooks/useClipboard";
import type { ContextualizedContact, MessagingChannel } from "../types/api";
import { Icon } from "./Icon";

interface ContactPanelProps {
  contact: ContextualizedContact;
  onSelectChannel?: (channel: MessagingChannel) => void;
  title?: string;
}

const NO_PREFILL_CHANNELS = new Set<MessagingChannel>(["slack", "mattermost", "tchap"]);

/** Panneau réutilisable inline avec message modifiable, copie presse-papiers et liens profonds. */
export function ContactPanel({
  contact,
  onSelectChannel,
  title = "Message pré-contextualisé",
}: ContactPanelProps) {
  const { copied, copy } = useClipboard();
  const [draft, setDraft] = useState(contact.message);

  return (
    <div className="card-muted stack-sm">
      <div className="stack-xs">
        <strong>{title}</strong>
        <small className="muted">Objet : {contact.subject}</small>
      </div>
      <textarea
        aria-label={title}
        className="contact-message-editor"
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        rows={5}
      />
      <div className="row">
        {contact.links.map((lnk) => {
          if (lnk.is_copy_only) {
            return (
              <button
                key={lnk.channel}
                type="button"
                className={lnk.channel === contact.default_channel ? "primary btn-sm" : "btn-sm"}
                onClick={() => {
                  void copy(draft);
                  onSelectChannel?.(lnk.channel);
                }}
              >
                <Icon name={copied ? "check" : "copy"} size={14} />
                <span>{copied ? "Copié ✓" : lnk.label}</span>
              </button>
            );
          }
          if (NO_PREFILL_CHANNELS.has(lnk.channel) && lnk.url) {
            return (
              <button
                key={lnk.channel}
                type="button"
                className={lnk.channel === contact.default_channel ? "primary btn-sm" : "btn-sm"}
                onClick={() => {
                  void copy(draft);
                  onSelectChannel?.(lnk.channel);
                  if (lnk.url) window.open(lnk.url, "_blank", "noopener,noreferrer");
                }}
              >
                <Icon name="external-link" size={14} />
                <span>Copier et ouvrir ({lnk.label})</span>
              </button>
            );
          }
          return (
            <a
              key={lnk.channel}
              href={lnk.url ?? "#"}
              target={lnk.channel === "mailto" ? undefined : "_blank"}
              rel="noopener noreferrer"
              className={
                lnk.channel === contact.default_channel
                  ? "btn-link primary btn-sm"
                  : "btn-link btn-sm"
              }
              onClick={() => onSelectChannel?.(lnk.channel)}
            >
              <Icon name={lnk.channel === "mailto" ? "mail" : "external-link"} size={14} />
              <span>{lnk.label}</span>
            </a>
          );
        })}
      </div>
    </div>
  );
}
