interface AvatarHexProps {
  name: string;
  size?: "sm" | "md" | "lg";
}

function getInitials(name: string): string {
  return name
    .trim()
    .split(/\s+/)
    .map((p) => p[0] ?? "")
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

function getToneIndex(name: string): number {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = (hash * 31 + name.charCodeAt(i)) >>> 0;
  }
  return hash % 6;
}

/**
 * Avatar hexagonal aux initiales avec couleur déterministe (classes CSS, zéro style inline).
 */
export function AvatarHex({ name, size = "md" }: AvatarHexProps) {
  const sizeClass =
    size === "sm" ? "avatar-hex-sm" : size === "lg" ? "avatar-hex-lg" : "";
  const toneClass = `avatar-tone-${getToneIndex(name)}`;
  return (
    <span className={`avatar-hex ${sizeClass} ${toneClass}`.trim()} aria-hidden="true">
      {getInitials(name) || "?"}
    </span>
  );
}
