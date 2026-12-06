import { useEffect, useState } from "react";
import { Icon } from "../../../shared/components/Icon";
import { useClipboard } from "../../../shared/hooks/useClipboard";
import { formatDateTimeUtc } from "../../../shared/services/formatters";
import { computePaternityFingerprint } from "../../../shared/services/paternity";
import type { InitiativeDetail } from "../../../shared/types/api";

interface PaternityCertificateProps {
  detail: InitiativeDetail;
}

/**
 * Encart sobre type sceau d'horodatage affichant une empreinte SHA-256 déterministe
 * calculée sur `id | created_by | created_at | title` (heure UTC réelle).
 */
export function PaternityCertificate({ detail }: PaternityCertificateProps) {
  const [fingerprint, setFingerprint] = useState<{ full: string; short: string } | null>(null);
  const { copy, copied } = useClipboard();

  useEffect(() => {
    if (typeof crypto === "undefined" || !crypto.subtle) {
      setFingerprint(null);
      return;
    }
    let cancelled = false;
    void computePaternityFingerprint(
      detail.id,
      detail.created_by,
      detail.created_at,
      detail.title,
    )
      .then((fp) => {
        if (!cancelled) setFingerprint(fp);
      })
      .catch(() => {
        if (!cancelled) setFingerprint(null);
      });
    return () => {
      cancelled = true;
    };
  }, [detail.id, detail.created_by, detail.created_at, detail.title]);

  if (!fingerprint) return null;

  const utcStamp = formatDateTimeUtc(detail.created_at);
  const proofText = `⬡ Paternité certifiée · ${detail.created_by_name} · ${utcStamp} UTC · ${fingerprint.short}`;

  return (
    <div className="paternity-cert">
      <span>
        ⬡ Paternité certifiée · <strong>{detail.created_by_name}</strong> · {utcStamp} UTC ·{" "}
        <span className="mono" title={`SHA-256 complet : ${fingerprint.full}`}>
          {fingerprint.short}
        </span>
      </span>
      {detail.co_initiators.length > 0 ? (
        <small className="muted">Co-initiateur(s) préservé(s) après fusion.</small>
      ) : null}
      <button
        type="button"
        className="btn-sm align-start no-print"
        onClick={() => void copy(proofText)}
      >
        <Icon name={copied ? "check" : "copy"} size={12} />
        <span>{copied ? "Copié ✓" : "Copier la preuve d'horodatage"}</span>
      </button>
    </div>
  );
}
