import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { ProjectRow } from "../app/components/ProjectRow";
import { project } from "./fixtures";

const NAME = "standup";

function show({
  onDelete = vi.fn(),
  onRename = vi.fn(),
  onSelect = vi.fn(),
  selected = false,
} = {}) {
  const view = render(
    <ProjectRow
      onDelete={onDelete}
      onRename={onRename}
      onSelect={onSelect}
      project={project("a-1", NAME)}
      selected={selected}
    />,
  );
  return { onDelete, onRename, onSelect, view };
}

const startRenaming = () => {
  fireEvent.click(screen.getByRole("button", { name: `Rename ${NAME}` }));
  return screen.getByLabelText(`Rename ${NAME}`);
};

test("shows the project's name and reports being picked", () => {
  const { onSelect, view } = show();

  expect(screen.getByRole("button", { name: NAME })).toBeDefined();
  fireEvent.click(screen.getByRole("button", { name: NAME }));
  expect(onSelect).toHaveBeenCalledTimes(1);
  expect(view.container.querySelector("span[aria-hidden]")?.className).not.toContain("bg-ink");
});

test("the picked row reads as picked, the idle one doesn't", () => {
  const { view } = show({ selected: true });

  expect(view.container.querySelector("span[aria-hidden]")?.className).toContain("bg-ink");
  expect(
    within(screen.getByRole("button", { name: NAME })).getByText(NAME).className,
  ).toContain("font-bold");

  view.unmount();
  const { view: idle } = show();
  expect(idle.container.querySelector("span[aria-hidden]")?.className).not.toContain("bg-ink");
  expect(
    within(screen.getByRole("button", { name: NAME })).getByText(NAME).className,
  ).not.toContain("font-bold");
});

test("renaming opens the field pre-filled and ready to type", () => {
  show();

  const field = startRenaming();

  expect(field).toHaveProperty("value", NAME);
  expect(document.activeElement).toBe(field);
});

test("renaming hands over the trimmed name", () => {
  const { onRename } = show();

  const field = startRenaming();
  fireEvent.change(field, { target: { value: "  weekly  " } });
  fireEvent.keyDown(field, { key: "Enter" });

  expect(onRename).toHaveBeenCalledWith("weekly");
  expect(screen.getByRole("button", { name: NAME })).toBeDefined();
});

test("blur commits, same as Enter", () => {
  const { onRename } = show();

  const field = startRenaming();
  fireEvent.change(field, { target: { value: "weekly" } });
  fireEvent.blur(field);

  expect(onRename).toHaveBeenCalledWith("weekly");
});

test("escape abandons a rename, and the blur it fires doesn't resurrect it", () => {
  const { onRename } = show();

  const field = startRenaming();
  fireEvent.change(field, { target: { value: "nope" } });
  fireEvent.keyDown(field, { key: "Escape" });
  fireEvent.blur(field);

  expect(onRename).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: NAME })).toBeDefined();
});

test("renaming to the name it already has changes nothing", () => {
  const { onRename } = show();

  const field = startRenaming();
  fireEvent.change(field, { target: { value: NAME } });
  fireEvent.keyDown(field, { key: "Enter" });

  expect(onRename).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: NAME })).toBeDefined();
});

test("an empty rename just closes", () => {
  const { onRename } = show();

  const field = startRenaming();
  fireEvent.change(field, { target: { value: "   " } });
  fireEvent.keyDown(field, { key: "Enter" });

  expect(onRename).not.toHaveBeenCalled();
  expect(screen.getByRole("button", { name: NAME })).toBeDefined();
});

test("delete hands the project over - asking first happens above, in the rail", () => {
  const { onDelete } = show();

  fireEvent.click(screen.getByRole("button", { name: `Delete ${NAME}` }));

  expect(onDelete).toHaveBeenCalledTimes(1);
});
