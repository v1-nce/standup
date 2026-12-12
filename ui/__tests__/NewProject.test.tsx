import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { NewProject } from "../app/components/NewProject";
import { project } from "./fixtures";

function show(create = vi.fn(() => Promise.resolve(project("c-3", "made")))) {
  render(<NewProject onCreate={create} />);
  fireEvent.click(screen.getByRole("button", { name: "+ New project" }));
  return { create, field: () => screen.getByLabelText("Name the new project") };
}

test("creating hands over the trimmed name and closes the field", async () => {
  const { create, field } = show();

  fireEvent.change(field(), { target: { value: "  Sprint demo  " } });
  fireEvent.keyDown(field(), { key: "Enter" });

  expect(create).toHaveBeenCalledWith("Sprint demo");
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "+ New project" })).toBeDefined(),
  );
});

test("a whitespace-only name is refused and the field stays open to correct it", () => {
  const { create, field } = show();

  fireEvent.change(field(), { target: { value: "   " } });
  fireEvent.keyDown(field(), { key: "Enter" });

  expect(create).not.toHaveBeenCalled();
  expect(field()).toHaveProperty("value", "   ");
});

test("an empty name is refused too", () => {
  const { create, field } = show();

  fireEvent.keyDown(field(), { key: "Enter" });

  expect(create).not.toHaveBeenCalled();
  expect(field()).toBeDefined();
});

test("clicking away from an empty field cancels instead of refusing", () => {
  const { create, field } = show();

  fireEvent.blur(field());

  expect(create).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: "+ New project" })).toBeDefined();
});
