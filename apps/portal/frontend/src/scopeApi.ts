export type Message = { role: "user" | "assistant"; content: string };
export type Brief = { title: string; goal: string; acceptance_criteria: string[] };
type Reply = { reply: string; brief: Brief | null };
export const MAX_CHAT_LENGTH = 2000;
export const MAX_TURNS = 8;

function isBrief(value: unknown): value is Brief {
  return typeof value === "object" && value !== null
    && "title" in value && typeof value.title === "string"
    && "goal" in value && typeof value.goal === "string"
    && "acceptance_criteria" in value && Array.isArray(value.acceptance_criteria)
    && value.acceptance_criteria.every((criterion: unknown) => typeof criterion === "string");
}

export async function clarifyChallenge(messages: Message[], token: string): Promise<Reply> {
  const response = await fetch("/api/challenge/chat", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
    signal: AbortSignal.timeout(55_000),
    redirect: "error",
  });
  if (response.status === 401) throw new Error("Access could not be verified. Sign in again or recheck your local access code.");
  if (response.status === 403) throw new Error("Your account is not allowed to start challenge conversations.");
  if (response.status === 422) throw new Error("This message could not be accepted. Check its length and try again.");
  if (!response.ok) throw new Error("The agent could not respond. Your message is still here; try again.");
  const value: unknown = await response.json();
  if (typeof value !== "object" || value === null
    || !("reply" in value) || typeof value.reply !== "string" || !value.reply.trim()
    || !("brief" in value) || (value.brief !== null && !isBrief(value.brief))) {
    throw new Error("The agent returned an invalid response. Try again.");
  }
  return { reply: value.reply, brief: value.brief };
}
