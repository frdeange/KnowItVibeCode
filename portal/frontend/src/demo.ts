export const MAX_CHALLENGE = 600;
export const MIN_CHALLENGE = 20;
export const MAX_JUSTIFICATION = 300;
const STORAGE_KEY = "knowit.build-studio.demo.v1";

export const examples = [
  { title: "Interactive 3D cube", text: "Build an interactive 3D cube that I can select, move and rotate with the mouse. I want to reset the scene at any time." },
  { title: "Equipment checkout", text: "Create an equipment checkout app so teams can borrow shared laptops and see what is available." },
  { title: "Team request tracker", text: "Build a team request tracker so employees can submit requests and follow their status." },
];

export const catalog = [
  {
    id: "equipment",
    title: "Equipment Checkout",
    owner: "Workplace Operations",
    description: "Reserve shared equipment, see what is available and track who has borrowed it.",
    terms: ["equipment checkout", "borrow equipment", "borrow shared", "reserve equipment", "equipment booking"],
    reason: "This app already covers borrowing and tracking shared equipment.",
  },
  {
    id: "requests",
    title: "Team Request Tracker",
    owner: "Business Operations",
    description: "Submit internal requests, route them to the right team and follow their progress.",
    terms: ["request tracker", "submit requests", "track requests", "request queue"],
    reason: "This app already handles intake and status tracking for team requests.",
  },
] as const;

type CatalogItem = (typeof catalog)[number];
type CatalogId = CatalogItem["id"];

type Decision =
  | { kind: "draft" }
  | { kind: "reuse"; catalogId: CatalogId }
  | { kind: "review"; reason: string }
  | { kind: "planned" };

export type Project = {
  id: string;
  challenge: string;
  createdAt: string;
  decision: Decision;
};

export type ProjectAction =
  | { type: "confirm" }
  | { type: "reuse"; catalogId: CatalogId }
  | { type: "request-review"; reason: string };

export const statusLabel: Record<Decision["kind"], string> = {
  draft: "Draft",
  reuse: "Reuse selected",
  review: "Review requested",
  planned: "Scope confirmed",
};

function validateChallenge(challenge: string): string {
  const text = challenge.trim();
  if (text.length < MIN_CHALLENGE || text.length > MAX_CHALLENGE) {
    throw new Error(`Enter a challenge between ${MIN_CHALLENGE} and ${MAX_CHALLENGE} characters.`);
  }
  return text;
}

export function newProject(challenge: string): Project {
  return { id: crypto.randomUUID(), challenge: validateChallenge(challenge), createdAt: new Date().toISOString(), decision: { kind: "draft" } };
}

export function reviseProject(project: Project, challenge: string): Project {
  if (project.decision.kind !== "draft") throw new Error("Only an undecided draft can be edited.");
  return { ...project, challenge: validateChallenge(challenge) };
}

export function projectTitle(challenge: string): string {
  const example = examples.find((item) => item.text === challenge);
  if (example) return example.title;
  const firstLine = challenge.split(/\n|[.!?](?:\s|$)/, 1)[0].trim();
  const text = firstLine || challenge;
  return text.length > 64 ? `${text.slice(0, 61).trimEnd()}...` : text;
}

export function findMatches(challenge: string): CatalogItem[] {
  const words = challenge.toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [];
  const normalized = ` ${words.join(" ")} `;
  return catalog.filter((item) => item.terms.some((term) => normalized.includes(` ${term} `)));
}

export function reviewProject(project: Project, action: ProjectAction): Project {
  if (project.decision.kind !== "draft") throw new Error("This draft already has a decision.");
  const matches = findMatches(project.challenge);
  switch (action.type) {
    case "confirm":
      if (matches.length) throw new Error("Resolve the catalog match before confirming a new project.");
      return { ...project, decision: { kind: "planned" } };
    case "reuse":
      if (!matches.some((item) => item.id === action.catalogId)) throw new Error("Select an app that matched this challenge.");
      return { ...project, decision: { kind: "reuse", catalogId: action.catalogId } };
    case "request-review": {
      if (!matches.length) throw new Error("No catalog match requires an exception.");
      const reason = action.reason.trim();
      if (reason.length < MIN_CHALLENGE || reason.length > MAX_JUSTIFICATION) {
        throw new Error(`Explain the exception in ${MIN_CHALLENGE} to ${MAX_JUSTIFICATION} characters.`);
      }
      return { ...project, decision: { kind: "review", reason } };
    }
  }
}

export function proposedWork(challenge: string): string[] {
  return /\b(3d|cube|cubes)\b/i.test(challenge)
    ? ["Display a selectable cube in a 3D scene.", "Move and rotate the cube with the mouse, and reset the scene.", "Verify the interaction in a browser test."]
    : ["Build the main workflow described in the challenge.", "Handle invalid input and show clear success and error states.", "Verify the main workflow in a browser test."];
}

function isDecision(value: unknown): value is Decision {
  if (typeof value !== "object" || value === null || !("kind" in value)) return false;
  switch (value.kind) {
    case "draft":
    case "planned":
      return true;
    case "reuse":
      return "catalogId" in value && catalog.some((item) => item.id === value.catalogId);
    case "review":
      return "reason" in value && typeof value.reason === "string";
    default:
      return false;
  }
}

function isProject(value: unknown): value is Project {
  return typeof value === "object" && value !== null
    && "id" in value && typeof value.id === "string"
    && "challenge" in value && typeof value.challenge === "string"
    && "createdAt" in value && typeof value.createdAt === "string" && !Number.isNaN(Date.parse(value.createdAt))
    && "decision" in value && isDecision(value.decision);
}

export function readProjects(storage: Storage): Project[] {
  const data = storage.getItem(STORAGE_KEY);
  if (data === null) return [];
  const parsed: unknown = JSON.parse(data);
  if (!Array.isArray(parsed) || !parsed.every(isProject)) throw new Error("Unexpected local project format.");
  return parsed;
}

export function writeProjects(storage: Storage, projects: Project[]): void {
  storage.setItem(STORAGE_KEY, JSON.stringify(projects));
}
