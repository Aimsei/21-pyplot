import { useClipboard } from "../hooks/useClipboard";
import type { ContextualizedContact, MessagingChannel } from "../types/api";

interface ContactPanelProps {
  contact: ContextualizedContact;
  onSelectChannel?: (channel: MessagingChannel) => void;
  title?: string;
}

/** Panneau réutilisable affichant le message pré-contextualisé copiable et les deep links. */
export function ContactPanel({
  contact,
  onSelectChannel,
  title = "Message pré-contextualisé",
}: ContactPanelProps) {
  const { copied, copy } = useClipboard();

  return (
    <div className="card-muted stack">
      <strong>{title}</strong>
      <small className="muted">Objet : {contact.subject}</small>
      <pre className="code-block">{contact.message}</pre>
      <div className="row">
        {contact.links.map((lnk) =>
          lnk.is_copy_only ? (
            <button
              key={lnk.channel}
              type="button"
              className={lnk.channel === contact.default_channel ? "primary" : undefined}
              onClick={() => {
                void copy(contact.message);
                onSelectChannel?.(lnk.channel);
              }}
            >
              {copied ? "Copié ✓" : lnk.label}
            </button>
          ) : (
            <a
              key={lnk.channel}
              href={lnk.url ?? "#"}
              target={lnk.channel === "mailto" ? undefined : "_blank"}
              rel="noreferrer"
              className={
                lnk.channel === contact.default_channel ? "btn-link primary" : "btn-link"
              }
              onClick={() => onSelectChannel?.(lnk.channel)}
            >
              {lnk.label}
            </a>
          ),
        )}
      </div>
    </div>
  );
}
