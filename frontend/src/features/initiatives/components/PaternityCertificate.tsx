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
 * Attestation discrète d'antériorité (empreinte SHA-256 calculée localement en UTC).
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
  const proofText = `Antériorité certifiée · ${detail.created_by_name} · ${utcStamp} UTC · ${fingerprint.short}`;

  return (
    <div className="row-between no-print">
      <small className="muted" title={`Empreinte de vérification : ${fingerprint.full}`}>
        Date de dépôt certifiée ({utcStamp} UTC)
      </small>
      <button
        type="button"
        className="btn-sm ghost"
        onClick={() => void copy(proofText)}
      >
        <Icon name={copied ? "check" : "copy"} size={12} />
        <span>{copied ? "Preuve copiée" : "Copier la preuve"}</span>
      </button>
    </div>
  );
}
