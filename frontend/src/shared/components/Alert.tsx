import type { ReactNode } from "react";
import { Icon, type IconName } from "./Icon";

interface AlertProps {
  tone?: "info" | "ok" | "warn" | "error";
  className?: string;
  children: ReactNode;
}

const ALERT_ICON: Record<"info" | "ok" | "warn" | "error", IconName> = {
  info: "sparkles",
  ok: "check",
  warn: "alert",
  error: "alert",
};

export function Alert({ tone = "info", className, children }: AlertProps) {
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={className ? `alert alert-${tone} ${className}` : `alert alert-${tone}`}
    >
      <Icon name={ALERT_ICON[tone]} size={17} />
      <div className="alert-body">{children}</div>
    </div>
  );
}
