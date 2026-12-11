import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { ConfirmDialog } from "../app/components/ConfirmDialog";

function show() {
  const onClose = vi.fn();
  const onConfirm = vi.fn();
  const { container } = render(
    <ConfirmDialog onClose={onClose} onConfirm={onConfirm} title="Delete standup?" />,
  );
  return { container, onClose, onConfirm };
}

beforeEach(() => {
  HTMLDialogElement.prototype.showModal = vi.fn();
  HTMLDialogElement.prototype.close = vi.fn();
});

test("confirming reports the choice, and leaves the closing to the caller", () => {
  const { onClose, onConfirm } = show();

  fireEvent.click(screen.getByText("Confirm"));

  expect(onConfirm).toHaveBeenCalled();
  expect(onClose).not.toHaveBeenCalled();
});

test("cancelling closes without confirming", () => {
  const { onClose, onConfirm } = show();

  fireEvent.click(screen.getByText("Cancel"));

  expect(onClose).toHaveBeenCalled();
  expect(onConfirm).not.toHaveBeenCalled();
});

test("escape closes it", () => {
  const { container, onClose, onConfirm } = show();

  // Escape belongs to the browser: on a modal dialog it runs the closing steps, and those end in
  // the close event the caller is told about. jsdom ships <dialog> as a bare element — no
  // keyboard, no closing steps — so the test presses the key and then performs what a browser
  // does with it.
  const dialog = container.querySelector("dialog")!;
  fireEvent.keyDown(dialog, { key: "Escape" });
  fireEvent(dialog, new Event("close"));

  expect(onClose).toHaveBeenCalled();
  expect(onConfirm).not.toHaveBeenCalled();
});
