import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApixLogo } from "./ApixLogo";
import { ComboboxMulti } from "./ComboboxMulti";
import { ConfirmDialog } from "./ConfirmDialog";
import { ContactModal } from "./ContactModal";
import { Drawer } from "./Drawer";
import { SafeLink, isSafeHttpUrl } from "./SafeLink";
import { ToastProvider } from "./ToastProvider";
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
  it("closes Drawer on Escape key", () => {
    const onClose = vi.fn();
    render(
      <Drawer open={true} title="Fiche test" onClose={onClose}>
        <p>Contenu</p>
      </Drawer>,
    );
    expect(screen.getByRole("dialog", { name: "Fiche test" })).toBeInTheDocument();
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
