import { useId, useMemo, useState } from "react";
import { Icon } from "./Icon";

export interface ComboboxOption {
  id: string;
  label: string;
  meta?: string;
  keywords?: string;
}

interface ComboboxMultiProps {
  label: string;
  placeholder?: string;
  options: ComboboxOption[];
  selectedIds: string[];
  onChange: (ids: string[]) => void;
  emptyText?: string;
}

/**
 * Combobox multi-sélection filtrable avec puces (chips) amovibles.
 * Remplace les longues listes de checkboxes à plat pour passer à l'échelle (500+ compétences / salariés).
 */
export function ComboboxMulti({
  label,
  placeholder = "Filtrer…",
  options,
  selectedIds,
  onChange,
  emptyText = "Aucun résultat.",
}: ComboboxMultiProps) {
  const inputId = useId();
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState(false);

  const byId = useMemo(() => {
    const map = new Map<string, ComboboxOption>();
    for (const opt of options) map.set(opt.id, opt);
    return map;
  }, [options]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return options.slice(0, 40);
    return options
      .filter((o) => {
        const hay = `${o.label} ${o.meta ?? ""} ${o.keywords ?? ""}`.toLowerCase();
        return hay.includes(q);
      })
      .slice(0, 40);
  }, [options, search]);

  const toggle = (id: string) => {
    if (selectedIds.includes(id)) {
      onChange(selectedIds.filter((x) => x !== id));
    } else {
      onChange([...selectedIds, id]);
    }
  };

  return (
    <div className="combobox-wrap">
      <label className="field" htmlFor={inputId}>
        <span>
          {label} ({selectedIds.length} sélectionné{selectedIds.length > 1 ? "s" : ""})
        </span>
        <input
          id={inputId}
          type="search"
          value={search}
          placeholder={placeholder}
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            setSearch(e.target.value);
            setOpen(true);
          }}
          onKeyDown={(e) => {
            if (e.key === "Escape") {
              setOpen(false);
            }
          }}
          aria-expanded={open}
        />
      </label>

      {selectedIds.length > 0 ? (
        <div className="combobox-chips" aria-label={`${label} sélectionnés`}>
          {selectedIds.map((id) => {
            const opt = byId.get(id);
            const text = opt?.label ?? id;
            return (
              <span key={id} className="combobox-chip">
                <span>{text}</span>
                <button
                  type="button"
                  className="combobox-chip-remove"
                  aria-label={`Retirer ${text}`}
                  onClick={() => toggle(id)}
                >
                  <Icon name="x" size={12} />
                </button>
              </span>
            );
          })}
        </div>
      ) : null}

      {open ? (
        <div className="stack-xs">
          <div className="combobox-list" role="listbox" aria-multiselectable="true" aria-label={label}>
            {filtered.length === 0 ? (
              <p className="muted card-compact mb-0">{emptyText}</p>
            ) : (
              filtered.map((opt) => {
                const isSelected = selectedIds.includes(opt.id);
                return (
                  <button
                    key={opt.id}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    className={`combobox-option ${isSelected ? "combobox-option-selected" : ""}`.trim()}
                    onClick={() => toggle(opt.id)}
                  >
                    <span>
                      {isSelected ? "✓ " : ""}
                      {opt.label}
                    </span>
                    {opt.meta ? <span className="combobox-option-meta">{opt.meta}</span> : null}
                  </button>
                );
              })
            )}
          </div>
          <div className="row-between">
            <small className="muted">
              {filtered.length} affiché(s) sur {options.length}
            </small>
            <button type="button" className="btn-sm ghost" onClick={() => setOpen(false)}>
              Fermer la liste
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
