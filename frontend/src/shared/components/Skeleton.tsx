interface SkeletonListProps {
  count?: number;
  label?: string;
}

/** Squelette léger de carte en attente de chargement (respecte `prefers-reduced-motion`). */
export function SkeletonCard() {
  return (
    <div className="skeleton-card" aria-hidden="true">
      <div className="skeleton skeleton-line-lg" />
      <div className="skeleton skeleton-line" />
      <div className="skeleton skeleton-line-sm" />
    </div>
  );
}

/** Liste de squelettes annoncée de façon accessible aux lecteurs d'écran. */
export function SkeletonList({ count = 3, label = "Chargement en cours…" }: SkeletonListProps) {
  return (
    <div className="stack" role="status" aria-live="polite" aria-label={label}>
      <span className="sr-only">{label}</span>
      {Array.from({ length: count }, (_, idx) => (
        <SkeletonCard key={idx} />
      ))}
    </div>
  );
}
