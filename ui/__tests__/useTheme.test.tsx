import { act, renderHook } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { useTheme } from "../app/hooks/useTheme";

beforeEach(() => {
  document.documentElement.classList.remove("dark");
  window.localStorage.clear();
  vi.restoreAllMocks();
});

test("toggle flips the dark class on <html> and the returned dark value", () => {
  const { result } = renderHook(() => useTheme());
  expect(result.current.dark).toBe(false);
  expect(document.documentElement.classList.contains("dark")).toBe(false);

  act(() => result.current.toggle());

  expect(result.current.dark).toBe(true);
  expect(document.documentElement.classList.contains("dark")).toBe(true);

  act(() => result.current.toggle());

  expect(result.current.dark).toBe(false);
  expect(document.documentElement.classList.contains("dark")).toBe(false);
});

test("toggle saves the choice to localStorage under standup-theme", () => {
  const { result } = renderHook(() => useTheme());

  act(() => result.current.toggle());

  expect(window.localStorage.getItem("standup-theme")).toBe("dark");

  act(() => result.current.toggle());

  expect(window.localStorage.getItem("standup-theme")).toBe("light");
});

test("toggle still works when localStorage throws", () => {
  const setItem = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new Error("quota exceeded");
  });
  const { result } = renderHook(() => useTheme());

  expect(() => act(() => result.current.toggle())).not.toThrow();

  // The failure was real: the write was attempted and blew up.
  expect(setItem).toHaveBeenCalledWith("standup-theme", "dark");
  expect(result.current.dark).toBe(true);
  expect(document.documentElement.classList.contains("dark")).toBe(true);
});
