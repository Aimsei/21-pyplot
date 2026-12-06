import { Icon } from "./Icon";

interface SafeLinkProps {
  href: string;
  label?: string;
}

/** Vérifie strictement qu'une URL utilise le schéma `http:` ou `https:`. */
export function isSafeHttpUrl(raw: string): boolean {
  try {
    const parsed = new URL(raw.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

/**
 * Rend un lien cliquable sécurisé (`http://` ou `https://` uniquement, `rel="noopener noreferrer"`).
 * Toute autre chaîne est rendue en texte brut monospace inoffensif.
 */
export function SafeLink({ href, label }: SafeLinkProps) {
  const trimmed = href.trim();
  if (!isSafeHttpUrl(trimmed)) {
    return <span className="mono">{label ?? trimmed}</span>;
  }
  return (
    <a href={trimmed} target="_blank" rel="noopener noreferrer" className="mono">
      {label ?? trimmed} <Icon name="external-link" size={12} />
    </a>
  );
}
