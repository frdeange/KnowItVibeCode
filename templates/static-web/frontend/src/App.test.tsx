import { renderToStaticMarkup } from "react-dom/server";
import { expect, it } from "vitest";
import { App } from "./App";

it("renders a browser-only example without an API connection prompt", () => {
  const html = renderToStaticMarkup(<App />);
  expect(html).toContain('role="status"');
  expect(html).toContain("Count: 0");
  expect(html).toContain("Increment");
  expect(html).not.toContain("Check connection");
});
