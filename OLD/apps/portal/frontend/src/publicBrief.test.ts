import { expect, it } from "vitest";
import { preparePublicBrief } from "./publicBrief";

const draft = { title: " Cube viewer ", goal: "Rotate a cube.\nReset the view.", acceptance_criteria: [" Select the cube. ", " Reset its orientation. "] };

it("keeps only the reviewed fields and trims their edges without changing internal text", () => {
  const withPrivateContext = { ...draft, transcript: ["Not for publication."] };
  expect(preparePublicBrief(withPrivateContext)).toEqual({
    title: "Cube viewer",
    goal: "Rotate a cube.\nReset the view.",
    acceptance_criteria: ["Select the cube.", "Reset its orientation."],
  });
});

it.each([
  { ...draft, title: " " },
  { ...draft, goal: " " },
  { ...draft, acceptance_criteria: ["Select the cube.", " "] },
  { ...draft, acceptance_criteria: ["Select the cube."] },
  { ...draft, acceptance_criteria: Array.from({ length: 6 }, (_, index) => `Criterion ${index + 1}`) },
])("does not produce a candidate from incomplete or out-of-range data", (incomplete) => {
  expect(preparePublicBrief(incomplete)).toBeNull();
});
