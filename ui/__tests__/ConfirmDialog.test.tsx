import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { ConfirmDialog } from "../app/components/ConfirmDialog";

// jsdom ships no <dialog>: showModal and close are missing and nothing closes the frame on
// Escape. The shim supplies only what a browser supplies, so the wiring left to test is the
// component's own.
beforeEach(() => {
  HTMLDialogElement.prototype.showModal = function (this: HTMLDialogElement) {
    this.setAttribute("open", "");
    this.addEventListener("keydown", (event) => {
      if (event.key === "Escape") this.close();
    });
  };
  HTMLDialogElement.prototype.close = function (this: HTMLDialogElement) {
    if (!this.hasAttribute("open")) return;
    this.removeAttribute("open");
    this.dispatchEvent(new Event("close"));
  };
});

function shown() {
  const onClose = vi.fn();
  const onConfirm = vi.fn();
  render(
    <ConfirmDialog
      confirmLabel="Delete"
      description="Everything derived from it goes too."
      onClose={onClose}
      onConfirm={onConfirm}
      title="Delete standup?"
    />,
  );
  return { onClose, onConfirm };
}

test("confirm hands the decision to onConfirm", () => {
  const { onClose, onConfirm } = shown();

  fireEvent.click(screen.getByRole("button", { name: "Delete" }));

  expect(onConfirm).toHaveBeenCalledTimes(1);
  expect(onClose).not.toHaveBeenCalled();
});

test("cancel closes without confirming", () => {
  const { onClose, onConfirm } = shown();

  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

  expect(onClose).toHaveBeenCalledTimes(1);
  expect(onConfirm).not.toHaveBeenCalled();
});

test("escape closes it", () => {
  const { onClose, onConfirm } = shown();

  fireEvent.keyDown(screen.getByRole("dialog"), { key: "Escape" });

  expect(onClose).toHaveBeenCalledTimes(1);
  expect(onConfirm).not.toHaveBeenCalled();
});
