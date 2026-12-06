/**
 * Calcul d'une empreinte SHA-256 déterministe pour le certificat de paternité horodaté.
 * Empreinte calculée sur `id | created_by | created_at | title` — zéro dépendance externe.
 */

export async function sha256Hex(input: string): Promise<string> {
  const data = new TextEncoder().encode(input);
  const hashBuffer = await crypto.subtle.digest("SHA-256", data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** Construit la chaîne canonique d'entrée pour l'empreinte de paternité. */
export function paternityCanonicalString(
  id: string,
  createdBy: string,
  createdAt: string,
  title: string,
): string {
  return `${id}|${createdBy}|${createdAt}|${title}`;
}

/** Calcule l'empreinte de paternité et retourne une version courte (4 premiers + 4 derniers caractères). */
export async function computePaternityFingerprint(
  id: string,
  createdBy: string,
  createdAt: string,
  title: string,
): Promise<{ full: string; short: string }> {
  const full = await sha256Hex(paternityCanonicalString(id, createdBy, createdAt, title));
  const short = `#${full.slice(0, 4)}…${full.slice(-4)}`;
  return { full, short };
}
