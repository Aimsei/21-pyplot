import type { KeyboardEvent } from "react";

/**
 * Helper d'accessibilité RGAA : navigation clavier Flèche gauche/droite/Début/Fin sur un `role="tablist"`.
 */
export function handleTablistKeyDown<T extends string>(
  e: KeyboardEvent<HTMLElement>,
  tabs: readonly T[],
  active: T,
  onSelect: (next: T) => void,
): void {
  const idx = tabs.indexOf(active);
  if (idx < 0 || tabs.length === 0) return;

  let nextIdx: number | null = null;
  if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
  else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
  else if (e.key === "Home") nextIdx = 0;
  else if (e.key === "End") nextIdx = tabs.length - 1;

  if (nextIdx === null) return;
  e.preventDefault();
  const next = tabs[nextIdx];
  if (next) {
    onSelect(next);
    const buttons = e.currentTarget.querySelectorAll<HTMLButtonElement>('[role="tab"]');
    buttons[nextIdx]?.focus();
  }
}
