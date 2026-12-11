export async function checkHealth(): Promise<void> {
  const response = await fetch("/api/health");
  if (!response.ok) {
    throw new Error(`API returned HTTP ${response.status}.`);
  }

  const body: unknown = await response.json();
  if (
    typeof body !== "object" ||
    body === null ||
    !("status" in body) ||
    body.status !== "ok"
  ) {
    throw new Error("The API returned an unexpected health response.");
  }
}
