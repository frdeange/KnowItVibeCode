const roles = ["Creator", "Reviewer", "PlatformOwner"] as const;
type Role = (typeof roles)[number];
export const isGuid = (value: unknown): value is string =>
  typeof value === "string" && /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(value);

type Employee = { tenant_id: string; object_id: string; roles: Role[] };

function isRole(value: unknown): value is Role {
  return roles.some((role) => value === role);
}

function isEmployee(value: unknown): value is Employee {
  return typeof value === "object" && value !== null
    && "tenant_id" in value && isGuid(value.tenant_id)
    && "object_id" in value && isGuid(value.object_id)
    && "roles" in value && Array.isArray(value.roles) && value.roles.length > 0 && value.roles.every(isRole);
}

export async function verifyEmployee(accessToken: string, tenantId: string): Promise<Employee> {
  const response = await fetch("/api/me", {
    headers: { Authorization: `Bearer ${accessToken}` },
    cache: "no-store",
    redirect: "error",
  });
  if (response.status === 401) throw new Error("The portal could not verify your session. Sign in again.");
  if (response.status === 403) throw new Error("Your account is not authorized to use Build Studio. Contact your administrator.");
  if (!response.ok) throw new Error("The portal identity service is unavailable. Try again later.");
  const employee: unknown = await response.json();
  if (!isEmployee(employee) || employee.tenant_id.toLowerCase() !== tenantId.toLowerCase()) {
    throw new Error("The portal returned an invalid identity response.");
  }
  return employee;
}
