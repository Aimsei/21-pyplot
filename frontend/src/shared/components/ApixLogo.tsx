interface ApixLogoProps {
  /** Titre de l'application lu dynamiquement depuis la configuration (défaut : Apix). */
  title?: string;
  /** Sous-titre organisationnel optionnel (ex. `config.organization_name`). */
  subtitle?: string;
  /** Hauteur du symbole hexagonal en pixels. */
  size?: number;
  /** Affiche le wordmark à côté de l'icône. */
  showWordmark?: boolean;
  /** Variante chromatique (`auto` s'adapte au thème clair `#1E293B` / sombre `#FAF8F3`). */
  variant?: "auto" | "light" | "dark" | "mono-dark" | "mono-light";
}

/**
 * Logo officiel Apix : 3 hexagones imbriqués (`#1E293B` / `#FAF8F3` + accent ambre `#E29B35`).
 * 100 % SVG inline, zéro dépendance externe, compatible CSP stricte `style-src 'self'`.
 */
export function ApixLogo({
  title = "Apix",
  subtitle,
  size = 32,
  showWordmark = true,
  variant = "auto",
}: ApixLogoProps) {
  const width = Math.round(size * 1.04);
  const variantClass = variant === "auto" ? "" : `apix-logo-${variant}`;

  return (
    <span className={`apix-logo ${variantClass}`.trim()}>
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 104 100"
        width={width}
        height={size}
        fill="none"
        className="apix-logo-mark"
        aria-hidden="true"
      >
        <polygon
          className="apix-hex-primary"
          points="56,27 44,47.8 20,47.8 8,27 20,6.2 44,6.2"
        />
        <polygon
          className="apix-hex-primary"
          points="56,73 44,93.8 20,93.8 8,73 20,52.2 44,52.2"
        />
        <polygon
          className="apix-hex-accent"
          points="95.8,50 83.8,70.8 59.8,70.8 47.8,50 59.8,29.2 83.8,29.2"
        />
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
