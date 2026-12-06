import type { ReactNode } from "react";

export type IconName =
  | "search"
  | "messages"
  | "folder"
  | "user"
  | "users"
  | "shield"
  | "settings"
  | "scale"
  | "lock"
  | "lock-open"
  | "globe"
  | "clock"
  | "check"
  | "x"
  | "arrow-right"
  | "reroute"
  | "thumbs-up"
  | "thumbs-down"
  | "copy"
  | "external-link"
  | "printer"
  | "plus"
  | "filter"
  | "sun"
  | "moon"
  | "menu"
  | "alert"
  | "sparkles"
  | "briefcase"
  | "award"
  | "chevron-down"
  | "mail"
  | "plane";

interface IconProps {
  name: IconName;
  size?: number;
  className?: string;
}

function renderPaths(name: IconName): ReactNode {
  switch (name) {
    case "search":
      return (
        <>
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </>
      );
    case "messages":
      return (
        <path d="M21 12a8 8 0 0 1-8 8H5l-2 2V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8Z" />
      );
    case "folder":
      return (
        <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z" />
      );
    case "user":
      return (
        <>
          <circle cx="12" cy="8" r="4" />
          <path d="M5 20a7 7 0 0 1 14 0" />
        </>
      );
    case "users":
      return (
        <>
          <circle cx="9" cy="8" r="3.5" />
          <path d="M3 20a6 6 0 0 1 12 0" />
          <circle cx="17" cy="9" r="2.5" />
          <path d="M16.5 14.5A5 5 0 0 1 21 20" />
        </>
      );
    case "shield":
      return <path d="M12 3 4 6.5V12c0 4.6 3.4 8.2 8 9.5 4.6-1.3 8-4.9 8-9.5V6.5L12 3Z" />;
    case "settings":
      return (
        <>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1" />
        </>
      );
    case "scale":
      return (
        <>
          <path d="M12 3v18M5 7h14M7 21h10" />
          <path d="m5 7-2.5 5a3 3 0 0 0 5 0L5 7ZM19 7l-2.5 5a3 3 0 0 0 5 0L19 7Z" />
        </>
      );
    case "lock":
      return (
        <>
          <rect x="5" y="11" width="14" height="9" rx="2" />
          <path d="M8 11V7a4 4 0 0 1 8 0v4" />
        </>
      );
    case "lock-open":
      return (
        <>
          <rect x="5" y="11" width="14" height="9" rx="2" />
          <path d="M8 11V7a4 4 0 0 1 7.6-1.6" />
        </>
      );
    case "globe":
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" />
        </>
      );
    case "clock":
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </>
      );
    case "check":
      return <path d="m5 12 4.5 4.5L19 7" />;
    case "x":
      return <path d="M6 6l12 12M18 6 6 18" />;
    case "arrow-right":
      return <path d="M5 12h14m-5-5 5 5-5 5" />;
    case "reroute":
      return (
        <>
          <path d="M4 17V13a4 4 0 0 1 4-4h11" />
          <path d="m15 5 4 4-4 4" />
        </>
      );
    case "thumbs-up":
      return (
        <path d="M7 11v9H4v-9h3Zm0 0 4-7a2 2 0 0 1 3 1.7V10h4.5a2 2 0 0 1 2 2.4l-1.2 6A2 2 0 0 1 17.3 20H7" />
      );
    case "thumbs-down":
      return (
        <path d="M7 13V4H4v9h3Zm0 0 4 7a2 2 0 0 0 3-1.7V14h4.5a2 2 0 0 0 2-2.4l-1.2-6A2 2 0 0 0 17.3 4H7" />
      );
    case "copy":
      return (
        <>
          <rect x="9" y="9" width="11" height="11" rx="2" />
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
        </>
      );
    case "external-link":
      return (
        <>
          <path d="M14 4h6v6M10 14 20 4" />
          <path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5" />
        </>
      );
    case "printer":
      return (
        <>
          <path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" />
          <rect x="6" y="14" width="12" height="7" rx="1" />
        </>
      );
    case "plus":
      return <path d="M12 5v14M5 12h14" />;
    case "filter":
      return <path d="M4 6h16M7 12h10M10 18h4" />;
    case "sun":
      return (
        <>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </>
      );
    case "moon":
      return <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5Z" />;
    case "menu":
      return <path d="M4 7h16M4 12h16M4 17h16" />;
    case "alert":
      return (
        <>
          <path d="M12 3 2.8 19a1 1 0 0 0 .9 1.5h16.6a1 1 0 0 0 .9-1.5L12 3Z" />
          <path d="M12 9v5M12 17.2h.01" />
        </>
      );
    case "sparkles":
      return (
        <path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3ZM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z" />
      );
    case "briefcase":
      return (
        <>
          <rect x="3" y="7" width="18" height="13" rx="2" />
          <path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" />
        </>
      );
    case "award":
      return (
        <>
          <circle cx="12" cy="9" r="5" />
          <path d="M9 13.5 7.5 21 12 18.5 16.5 21 15 13.5" />
        </>
      );
    case "chevron-down":
      return <path d="m6 9 6 6 6-6" />;
    case "mail":
      return (
        <>
          <rect x="3" y="5" width="18" height="14" rx="2" />
          <path d="m4 7 8 6 8-6" />
        </>
      );
    case "plane":
      return <path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5Z" />;
  }
}

/** Micro-set d'icônes SVG inline (trait 1.75px, 100 % local / Air-Gapped, zéro dépendance). */
export function Icon({ name, size = 18, className }: IconProps) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className ? `icon ${className}` : "icon"}
      aria-hidden="true"
    >
      {renderPaths(name)}
    </svg>
  );
}
