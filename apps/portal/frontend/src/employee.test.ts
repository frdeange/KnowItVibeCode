import { afterEach, expect, it, vi } from "vitest";
import { verifyEmployee } from "./employee";

const tenant = "00000000-0000-4000-8000-000000000001";
const employee = { tenant_id: tenant, object_id: "15f58da6-9ea1-497f-8833-8caf75d6f01f", roles: ["Creator"] };

afterEach(() => vi.unstubAllGlobals());

it("uses the delegated access token and trusts only a verified identity from the expected tenant", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(Response.json(employee))
    .mockResolvedValueOnce(Response.json({ ...employee, tenant_id: employee.object_id }));
  vi.stubGlobal("fetch", fetch);
  await expect(verifyEmployee("test-api-token", tenant)).resolves.toEqual(employee);
  expect(fetch).toHaveBeenCalledWith("/api/me", expect.objectContaining({ headers: { Authorization: "Bearer test-api-token" } }));
  await expect(verifyEmployee("test-api-token", tenant)).rejects.toThrow("invalid identity response");
});

it("surfaces API authorization and availability failures instead of admitting the user", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(new Response(null, { status: 403 }))
    .mockResolvedValueOnce(new Response(null, { status: 503 })));
  await expect(verifyEmployee("test-api-token", tenant)).rejects.toThrow("not authorized");
  await expect(verifyEmployee("test-api-token", tenant)).rejects.toThrow("unavailable");
});
