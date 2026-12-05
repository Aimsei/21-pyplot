import type { ReactNode } from "react";

interface AlertProps {
  tone?: "info" | "ok" | "warn" | "error";
  children: ReactNode;
}

export function Alert({ tone = "info", children }: AlertProps) {
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`alert alert-${tone}`}>
      {children}
    </div>
  );
}
