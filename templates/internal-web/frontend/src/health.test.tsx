import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { checkHealth } from "./health";

afterEach(() => vi.unstubAllGlobals());

it("renders an accessible connection check on the starter page", () => {
  const html = renderToStaticMarkup(<App />);
  expect(html).toContain("Your application starts here.");
  expect(html).toMatch(/<button[^>]*>Check connection<\/button>/);
  expect(html).toContain('role="status"');
});

it("accepts a healthy API response", async () => {
  const fetchResponse = vi.fn().mockResolvedValue(Response.json({ status: "ok" }));
  vi.stubGlobal("fetch", fetchResponse);
  await expect(checkHealth()).resolves.toBeUndefined();
  expect(fetchResponse).toHaveBeenCalledWith("/api/health");
});

it("fails when the response is not a healthy API response", async () => {
  const fetchResponse = vi.fn()
    .mockResolvedValueOnce(Response.json({}, { status: 503 }))
    .mockResolvedValueOnce(Response.json({ status: "unavailable" }));
  vi.stubGlobal("fetch", fetchResponse);
  await expect(checkHealth()).rejects.toThrow("HTTP 503");
  await expect(checkHealth()).rejects.toThrow("unexpected health response");
});
