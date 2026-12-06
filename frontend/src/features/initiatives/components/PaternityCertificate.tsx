import { useEffect, useState } from "react";
import { useClipboard } from "../../../shared/hooks/useClipboard";
import { formatDateTime } from "../../../shared/services/formatters";
import { computePaternityFingerprint } from "../../../shared/services/paternity";
import type { InitiativeDetail } from "../../../shared/types/api";

interface PaternityCertificateProps {
  detail: InitiativeDetail;
}

/**
 * Encart sobre type sceau d'horodatage affichant une empreinte SHA-256 déterministe
 * calculée sur `id | created_by | created_at | title`.
 */
export function PaternityCertificate({ detail }: PaternityCertificateProps) {
  const [fingerprint, setFingerprint] = useState<{ full: string; short: string } | null>(null);
  const { copy, copied } = useClipboard();

  useEffect(() => {
    let cancelled = false;
    void computePaternityFingerprint(
      detail.id,
      detail.created_by,
      detail.created_at,
      detail.title,
    ).then((fp) => {
      if (!cancelled) setFingerprint(fp);
    });
    return () => {
      cancelled = true;
    };
  }, [detail.id, detail.created_by, detail.created_at, detail.title]);

  if (!fingerprint) return null;

  const proofText = `⬡ Paternité certifiée · ${detail.created_by_name} · ${formatDateTime(detail.created_at)} UTC · ${fingerprint.short}`;

  return (
    <div className="paternity-cert stack" style={{ gap: "4px" }}>
      <span>
        ⬡ Paternité certifiée · <strong>{detail.created_by_name}</strong> ·{" "}
        {formatDateTime(detail.created_at)} UTC ·{" "}
        <span className="mono">{fingerprint.short}</span>
      </span>
      {detail.co_initiators.length > 0 ? (
        <small className="muted">Co-initiatrice(s) préservée(s) après fusion.</small>
      ) : null}
      <button
        type="button"
        onClick={() => void copy(proofText)}
        style={{ alignSelf: "flex-start", fontSize: "0.78rem", padding: "0.2rem 0.5rem" }}
      >
        {copied ? "Copié ✓" : "Copier la preuve d'horodatage"}
      </button>
    </div>
  );
}
