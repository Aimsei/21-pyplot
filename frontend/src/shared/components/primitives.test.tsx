import { useEffect } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { selectConciseDemoUsers } from "../../app/Layout";
import { ApixLogo } from "./ApixLogo";
import { ComboboxMulti } from "./ComboboxMulti";
import { ConfirmDialog } from "./ConfirmDialog";
import { ContactModal } from "./ContactModal";
import { Drawer } from "./Drawer";
import { SafeLink, isSafeHttpUrl } from "./SafeLink";
import { ToastProvider, useToast } from "./ToastProvider";
import { readInitialTheme } from "../hooks/useTheme";

describe("ApixLogo", () => {
  it("renders the 3 interlocking hexagons, dynamic title and organization subtitle", () => {
    const { container } = render(<ApixLogo title="Apix" subtitle="Org Souveraine" />);
    expect(container.querySelectorAll("polygon")).toHaveLength(3);
    expect(container.querySelectorAll(".apix-hex-primary")).toHaveLength(2);
    expect(container.querySelectorAll(".apix-hex-accent")).toHaveLength(1);
    expect(screen.getByText("Apix")).toBeInTheDocument();
    expect(screen.getByText("Org Souveraine")).toBeInTheDocument();
  });
});

describe("useTheme default", () => {
  it("defaults to light mode when no explicit user preference is stored", () => {
    window.localStorage.removeItem("apix_theme_pref");
    expect(readInitialTheme()).toBe("light");
    window.localStorage.setItem("apix_theme_pref", "dark");
    expect(readInitialTheme()).toBe("dark");
    window.localStorage.removeItem("apix_theme_pref");
  });
});

describe("SafeLink", () => {
  it("validates http/https URLs strictly and rejects javascript: URLs", () => {
    expect(isSafeHttpUrl("https://gitlab.internal/mr/42")).toBe(true);
    expect(isSafeHttpUrl("http://wiki.internal/doc")).toBe(true);
    expect(isSafeHttpUrl("javascript:alert(1)")).toBe(false);
    expect(isSafeHttpUrl("data:text/html,boom")).toBe(false);

    const { rerender } = render(<SafeLink href="https://gitlab.internal/mr/42" />);
    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("href", "https://gitlab.internal/mr/42");
    expect(link).toHaveAttribute("rel", "noopener noreferrer");

    rerender(<SafeLink href="javascript:alert(1)" />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
    expect(screen.getByText("javascript:alert(1)")).toBeInTheDocument();
  });
});

describe("Drawer & ConfirmDialog", () => {
  it("closes Drawer on Escape key and resizes via slider and keyboard separator", () => {
    const onClose = vi.fn();
    render(
      <Drawer open={true} title="Fiche test" onClose={onClose}>
        <p>Contenu</p>
      </Drawer>,
    );
    const dialog = screen.getByRole("dialog", { name: "Fiche test" });
    expect(dialog).toBeInTheDocument();
    expect(dialog).toHaveClass("drawer-w-3");

    const slider = screen.getByRole("slider", { name: "Largeur du panneau" });
    fireEvent.change(slider, { target: { value: "8" } });
    expect(dialog).toHaveClass("drawer-w-8");

    const separator = screen.getByRole("separator", { name: "Redimensionner le panneau" });
    fireEvent.keyDown(separator, { key: "ArrowLeft" });
    expect(dialog).toHaveClass("drawer-w-9");

    fireEvent.keyDown(document, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("invokes onConfirm and onCancel in ConfirmDialog", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(
      <ConfirmDialog
        open={true}
        title="Purge RGPD"
        description="Action irréversible"
        confirmLabel="Purger"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />,
    );
    expect(screen.getByRole("alertdialog", { name: "Purge RGPD" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Purger" }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    fireEvent.keyDown(document, { key: "Escape" });
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});

describe("ComboboxMulti", () => {
  it("filters options by keyword, selects and removes chips", () => {
    const onChange = vi.fn();
    render(
      <ComboboxMulti
        label="Compétences"
        options={[
          { id: "1", label: "Infrastructure PKI", meta: "Cyber", keywords: "X509 mTLS" },
          { id: "2", label: "Audit SBOM", meta: "SecOps", keywords: "CycloneDX" },
        ]}
        selectedIds={["1"]}
        onChange={onChange}
      />,
    );

    const input = screen.getByRole("searchbox");
    fireEvent.focus(input);
    fireEvent.change(input, { target: { value: "cyclonedx" } });
    expect(screen.getByRole("option", { name: /Audit SBOM/ })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /Infrastructure PKI/ })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("option", { name: /Audit SBOM/ }));
    expect(onChange).toHaveBeenCalledWith(["1", "2"]);

    fireEvent.click(screen.getByRole("button", { name: "Retirer Infrastructure PKI" }));
    expect(onChange).toHaveBeenCalledWith([]);
  });
});

describe("ContactModal", () => {
  it("allows switching channel tabs, editing message and shows Slack copy-and-open hint", () => {
    render(
      <ToastProvider>
        <ContactModal
          open={true}
          targetName="Julien Mercier"
          onClose={vi.fn()}
          contact={{
            subject: "Question PKI",
            message: "Bonjour Julien,",
            default_channel: "teams",
            links: [
              { channel: "teams", label: "Ouvrir Teams", url: "https://teams.local/chat", is_copy_only: false },
              { channel: "slack", label: "Ouvrir Slack", url: "https://slack.local/dm", is_copy_only: false },
              { channel: "copy", label: "Copier", url: null, is_copy_only: true },
            ],
          }}
        />
      </ToastProvider>,
    );

    const editor = screen.getByRole("textbox");
    fireEvent.change(editor, { target: { value: "Bonjour Julien, merci !" } });
    expect(editor).toHaveValue("Bonjour Julien, merci !");

    fireEvent.click(screen.getByRole("tab", { name: "Slack" }));
    expect(screen.getByText(/ne supporte pas le pré-remplissage direct/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Copier et ouvrir Slack/ })).toBeInTheDocument();
  });
});

describe("ToastProvider stability", () => {
  it("keeps context reference stable and displays a notice only once", () => {
    let effectRuns = 0;
    function Trigger({ msg }: { msg: string }) {
      const toast = useToast();
      useEffect(() => {
        effectRuns += 1;
        toast.push(msg, "ok");
      }, [msg, toast]);
      return null;
    }

    render(
      <ToastProvider>
        <Trigger msg="Message envoyé" />
      </ToastProvider>,
    );

    expect(effectRuns).toBe(1);
    expect(screen.getAllByText("Message envoyé")).toHaveLength(1);
  });
});

describe("selectConciseDemoUsers", () => {
  it("reduces a large directory to 4 representative distinct roles", () => {
    const mk = (id: string, role: "employee" | "expert" | "manager" | "admin", groups: string[]) => ({
      id,
      email: `${id}@demo.local`,
      full_name: id,
      role,
      hierarchy_level: 2,
      department_name: "Dept",
      job_title: null,
      availability_status: "open",
      group_codes: groups,
      demo_hint: "hint",
    });

    const list = [
      mk("emp1", "employee", ["GRP_ALL"]),
      mk("emp2", "employee", ["GRP_ALL", "GRP_X"]),
      mk("exp1", "expert", ["GRP_ALL"]),
      mk("exp2", "expert", ["GRP_ALL", "GRP_X", "GRP_Y"]),
      mk("mgr1", "manager", ["GRP_ALL"]),
      mk("mgr2", "manager", ["GRP_ALL", "GRP_X"]),
      mk("adm1", "admin", ["GRP_ALL"]),
    ];

    const picked = selectConciseDemoUsers(list, "emp1");
    expect(picked.map((u) => u.id)).toEqual(["emp1", "exp2", "mgr2", "adm1"]);
  });
});
