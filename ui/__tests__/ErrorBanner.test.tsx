import { fireEvent, render, screen } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { ErrorBanner } from "../app/components/ErrorBanner";

test("the failure is announced to assistive tech as it appears", () => {
  render(<ErrorBanner message="the deck failed" />);

  expect(screen.getByRole("alert")).toHaveProperty("textContent", "the deck failed");
});

test("without a hand-over for the error there is nothing to dismiss", () => {
  render(<ErrorBanner message="the deck failed" />);

  expect(screen.queryByRole("button", { name: "Dismiss error" })).toBeNull();
});

test("dismissing hands the error's clearing to its owner", () => {
  const onDismiss = vi.fn();
  render(<ErrorBanner message="the deck failed" onDismiss={onDismiss} />);

  fireEvent.click(screen.getByRole("button", { name: "Dismiss error" }));

  expect(onDismiss).toHaveBeenCalled();
});
