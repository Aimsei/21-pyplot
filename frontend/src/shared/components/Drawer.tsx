import { useCallback, useEffect, useId, useRef, useState, type ReactNode } from "react";
import { Icon } from "./Icon";

interface DrawerProps {
  open: boolean;
  title: string;
  subtitle?: string;
  headerActions?: ReactNode;
  resizable?: boolean;
  onClose: () => void;
  children: ReactNode;
}

const FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

const WIDTH_STEPS_PX = [480, 530, 580, 640, 700, 760, 840, 920, 1000, 1100, 1200, 1320, 1480];
const DEFAULT_WIDTH_STEP = 3;
const MAX_WIDTH_STEP = WIDTH_STEPS_PX.length - 1;

function pxToNearestStep(px: number): number {
  let bestIdx = 0;
  let bestDist = Number.POSITIVE_INFINITY;
  for (let i = 0; i < WIDTH_STEPS_PX.length; i++) {
    const stepPx = WIDTH_STEPS_PX[i];
    if (stepPx === undefined) continue;
    const dist = Math.abs(stepPx - px);
    if (dist < bestDist) {
      bestDist = dist;
      bestIdx = i;
    }
  }
  return bestIdx;
}

/**
 * Tiroir latéral droit accessible (`role="dialog"`, piège de focus clavier, fermeture `Escape`,
 * clic extérieur et redimensionnement par glisser-déposer ou curseur sans style inline).
 */
export function Drawer({
  open,
  title,
  subtitle,
  headerActions,
  resizable = true,
  onClose,
  children,
}: DrawerProps) {
  const titleId = useId();
  const sliderId = useId();
  const panelRef = useRef<HTMLDivElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const [widthStep, setWidthStep] = useState(DEFAULT_WIDTH_STEP);
  const [resizing, setResizing] = useState(false);

  const startResize = useCallback(
    (e: React.PointerEvent<HTMLDivElement>) => {
      if (!resizable) return;
      e.preventDefault();
      setResizing(true);

      const onPointerMove = (moveEvent: PointerEvent) => {
        const desiredWidth = window.innerWidth - moveEvent.clientX;
        setWidthStep(pxToNearestStep(desiredWidth));
      };

      const onPointerUp = () => {
        setResizing(false);
        window.removeEventListener("pointermove", onPointerMove);
        window.removeEventListener("pointerup", onPointerUp);
      };

      window.addEventListener("pointermove", onPointerMove);
      window.addEventListener("pointerup", onPointerUp);
    },
    [resizable],
  );

  useEffect(() => {
    if (!open) return;
    previousFocusRef.current = document.activeElement as HTMLElement | null;
    const panel = panelRef.current;
    const firstFocusable = panel?.querySelector<HTMLElement>(FOCUSABLE_SELECTOR);
    firstFocusable?.focus();

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        return;
      }
      if (e.key === "Tab" && panel) {
        const nodes = Array.from(panel.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR));
        if (nodes.length === 0) return;
        const first = nodes[0];
        const last = nodes[nodes.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last?.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first?.focus();
        }
      }
    };

    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
      previousFocusRef.current?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;

  const panelClasses = [
    "drawer-panel",
    resizable ? `drawer-w-${widthStep}` : "",
    resizing ? "drawer-resizing" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div
      className="drawer-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        ref={panelRef}
        className={panelClasses}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
      >
        {resizable ? (
          <div
            className="drawer-resize-handle no-print"
            role="separator"
            aria-orientation="vertical"
            aria-label="Redimensionner le panneau"
            aria-valuemin={0}
            aria-valuemax={MAX_WIDTH_STEP}
            aria-valuenow={widthStep}
            tabIndex={0}
            title="Glisser pour ajuster la largeur"
            onPointerDown={startResize}
            onKeyDown={(e) => {
              if (e.key === "ArrowLeft") {
                e.preventDefault();
                setWidthStep((s) => Math.min(MAX_WIDTH_STEP, s + 1));
              } else if (e.key === "ArrowRight") {
                e.preventDefault();
                setWidthStep((s) => Math.max(0, s - 1));
              }
            }}
          />
        ) : null}

        <header className="drawer-header">
          <div className="stack-xs grow">
            <h2 id={titleId}>{title}</h2>
            {subtitle ? <small className="muted">{subtitle}</small> : null}
          </div>
          <div className="row-nowrap no-print">
            {resizable ? (
              <label className="drawer-width-control" htmlFor={sliderId} title="Ajuster la largeur">
                <span>Largeur</span>
                <input
                  id={sliderId}
                  type="range"
                  className="drawer-width-slider"
                  min={0}
                  max={MAX_WIDTH_STEP}
                  step={1}
                  value={widthStep}
                  onChange={(e) => setWidthStep(Number(e.target.value))}
                  aria-label="Largeur du panneau"
                />
              </label>
            ) : null}
            {headerActions}
            <button
              type="button"
              className="btn-icon ghost"
              onClick={onClose}
              aria-label="Fermer le panneau"
              title="Fermer (Échap)"
            >
              <Icon name="x" size={18} />
            </button>
          </div>
        </header>
        <div className="drawer-body">{children}</div>
      </div>
    </div>
  );
}
