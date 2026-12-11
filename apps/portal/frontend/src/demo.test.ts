import { describe, expect, it } from "vitest";
import { examples, findMatches, newProject, reviewProject, reviseProject } from "./demo";

describe("demo project decisions", () => {
  it("allows unrelated work to proceed without treating sample keywords as substrings", () => {
    const project = newProject(`${examples[0].text} Do not track requestsExtra.`);
    expect(findMatches(project.challenge)).toEqual([]);
    expect(reviewProject(project, { type: "confirm" }).decision).toEqual({ kind: "planned" });
  });

  it("blocks confirmation for a match and accepts only a matching reuse choice", () => {
    const project = newProject("Teams need to BORROW EQUIPMENT such as spare laptops.");
    expect(() => reviewProject(project, { type: "confirm" })).toThrow("Resolve the catalog match");
    expect(() => reviewProject(project, { type: "reuse", catalogId: "requests" })).toThrow("matched this challenge");
    const reused = reviewProject(project, { type: "reuse", catalogId: "equipment" });
    expect(reused.decision).toEqual({ kind: "reuse", catalogId: "equipment" });
    expect(() => reviewProject(reused, { type: "confirm" })).toThrow("already has a decision");
  });

  it("keeps a justified duplicate in review instead of planning a second build", () => {
    const project = newProject(examples[1].text);
    expect(() => reviewProject(project, { type: "request-review", reason: "   too short   " })).toThrow("Explain the exception");
    const reason = "The existing app cannot support external training equipment.";
    const reviewed = reviewProject(project, { type: "request-review", reason });
    expect(reviewed.decision).toEqual({ kind: "review", reason });
    expect(() => reviewProject(reviewed, { type: "confirm" })).toThrow("already has a decision");
  });

  it("rechecks an edited draft without creating another project", () => {
    const project = newProject(examples[0].text);
    const updated = reviseProject(project, examples[2].text);
    expect(updated.id).toBe(project.id);
    expect(() => reviewProject(updated, { type: "confirm" })).toThrow("Resolve the catalog match");
    const confirmed = reviewProject(project, { type: "confirm" });
    expect(() => reviseProject(confirmed, examples[2].text)).toThrow("Only an undecided draft");
  });
});
