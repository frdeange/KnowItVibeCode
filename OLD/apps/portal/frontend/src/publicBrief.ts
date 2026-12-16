import type { Brief } from "./scopeApi";

export const MIN_CRITERIA = 2;
export const MAX_CRITERIA = 5;

export function preparePublicBrief(draft: Brief): Brief | null {
  const title = draft.title.trim();
  const goal = draft.goal.trim();
  const acceptance_criteria = draft.acceptance_criteria.map((criterion) => criterion.trim());
  if (!title || !goal || acceptance_criteria.some((criterion) => !criterion)
    || acceptance_criteria.length < MIN_CRITERIA || acceptance_criteria.length > MAX_CRITERIA) {
    return null;
  }
  return { title, goal, acceptance_criteria };
}
