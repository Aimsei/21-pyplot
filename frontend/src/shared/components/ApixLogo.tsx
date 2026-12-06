interface ApixLogoProps {
  /** Titre de l'application lu dynamiquement depuis la configuration (jamais figé si marque blanche). */
  title?: string;
  /** Sous-titre organisationnel optionnel (ex. `config.organization_name`). */
  subtitle?: string;
  /** Taille du symbole hexagonal en pixels. */
  size?: number;
  /** Affiche le wordmark à côté de l'icône. */
  showWordmark?: boolean;
  /** Variante chromatique (par défaut bicolore Bleu Nuit + Ambre). */
  variant?: "default" | "mono-dark" | "mono-light";
}

/**
 * Logo hexagonal vectoriel Apix (alvéole + 3 nœuds humains reliés en Y).
 * 100 % SVG inline, zéro dépendance externe.
 */
export function ApixLogo({
  title = "Apix",
  subtitle,
  size = 32,
  showWordmark = true,
  variant = "default",
}: ApixLogoProps) {
  const hexFill = variant === "mono-light" ? "#FFFFFF" : "#1A2E4C";
  const linkStroke =
    variant === "mono-dark" ? "#FFFFFF" : variant === "mono-light" ? "#1A2E4C" : "#E8AA2E";
  const outerNodeFill = variant === "mono-light" ? "#1A2E4C" : "#FFFFFF";
  const centerNodeFill = variant === "mono-dark" ? "#FFFFFF" : "#E8AA2E";

  return (
    <span className="apix-logo">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 40 40"
        width={size}
        height={size}
        fill="none"
        className="apix-logo-mark"
        aria-hidden="true"
      >
        <path
          d="M20 3.2L34.55 11.6V28.4L20 36.8L5.45 28.4V11.6L20 3.2Z"
          fill={hexFill}
        />
        <path
          d="M20 20L20 11.5M20 20L27.4 24.3M20 20L12.6 24.3"
          stroke={linkStroke}
          strokeWidth="2.2"
          strokeLinecap="round"
        />
        <circle cx="20" cy="11.2" r="2.6" fill={outerNodeFill} />
        <circle cx="27.6" cy="24.4" r="2.6" fill={outerNodeFill} />
        <circle cx="12.4" cy="24.4" r="2.6" fill={outerNodeFill} />
        <circle cx="20" cy="20" r="3.2" fill={centerNodeFill} />
      </svg>
      {showWordmark ? (
        <span className="apix-logo-text">
          <strong className="apix-logo-wordmark">{title}</strong>
          {subtitle ? <span className="apix-logo-subtitle">{subtitle}</span> : null}
        </span>
      ) : null}
    </span>
  );
}
