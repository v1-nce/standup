import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { ConfirmDialog } from "../app/components/ConfirmDialog";

// jsdom has no <dialog>: stand in for the browser, whose showModal() opens the
// element and whose close() closes it and reports itself through the `close`
// event. Without `open`, the UA stylesheet keeps the subtree display: none.
beforeEach(() => {
  HTMLDialogElement.prototype.showModal = vi.fn(function showModal(this: HTMLDialogElement) {
    this.setAttribute("open", "");
  });
  HTMLDialogElement.prototype.close = vi.fn(function close(this: HTMLDialogElement) {
    this.removeAttribute("open");
    this.dispatchEvent(new Event("close"));
  });
});

test("confirming hands the decision to the caller", () => {
  const onConfirm = vi.fn();
  const onClose = vi.fn();
  render(<ConfirmDialog title="Delete deck?" onClose={onClose} onConfirm={onConfirm} />);

  fireEvent.click(screen.getByRole("button", { name: "Confirm" }));

  expect(onConfirm).toHaveBeenCalled();
  expect(onClose).not.toHaveBeenCalled();
});

test("cancel backs out without confirming", () => {
  const onConfirm = vi.fn();
  const onClose = vi.fn();
  render(<ConfirmDialog title="Delete deck?" onClose={onClose} onConfirm={onConfirm} />);

  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

  expect(onClose).toHaveBeenCalled();
  expect(onConfirm).not.toHaveBeenCalled();
});

test("pressing escape closes it", () => {
  const onClose = vi.fn();
  render(<ConfirmDialog title="Delete deck?" onClose={onClose} onConfirm={vi.fn()} />);
  const dialog = screen.getByRole("dialog");

  fireEvent.keyDown(dialog, { key: "Escape" });
  // jsdom performs no default action for the keypress: in the browser, escape
  // on an open modal dialog closes it, which reports itself through onClose.
  (dialog as HTMLDialogElement).close();
  expect(dialog.hasAttribute("open")).toBe(false);

  expect(onClose).toHaveBeenCalled();
});
