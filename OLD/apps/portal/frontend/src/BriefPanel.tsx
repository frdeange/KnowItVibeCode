import { useId, useRef, useState } from "react";
import type { FormEvent } from "react";
import { MAX_CRITERIA, MIN_CRITERIA, preparePublicBrief } from "./publicBrief";
import type { Brief } from "./scopeApi";
import { Icon, SectionHeading } from "./ui";

export type BriefReview = {
  source: Brief;
  draft: Brief;
  stage: "edit" | "preview" | "confirmed";
};

type Props = {
  proposal: Brief | null;
  review: BriefReview | null;
  waiting: boolean;
  onChange: (review: BriefReview) => void;
};

function BriefDetails({ brief }: { brief: Brief }) {
  return (
    <div className="brief-details">
      <h3>{brief.title}</h3>
      <p>{brief.goal}</p>
      <h4>Acceptance criteria</h4>
      <ul className="check-list">{brief.acceptance_criteria.map((criterion, index) => (
        <li key={index}><Icon name="check" size={16} /><span>{criterion}</span></li>
      ))}</ul>
    </div>
  );
}

export function BriefPanel({ proposal, review, waiting, onChange }: Props) {
  const [formError, setFormError] = useState(false);
  const panel = useRef<HTMLElement>(null);
  const id = useId();

  function changeStage(next: BriefReview) {
    setFormError(false);
    onChange(next);
    panel.current?.focus();
  }

  function preview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!review || review.stage !== "edit" || waiting) return;
    const prepared = preparePublicBrief(review.draft);
    if (!prepared) {
      setFormError(true);
      return;
    }
    changeStage({ ...review, draft: prepared, stage: "preview" });
  }

  function editDraft(draft: Brief) {
    if (!review) return;
    setFormError(false);
    onChange({ ...review, draft });
  }

  return (
    <aside ref={panel} tabIndex={-1} className="panel brief-panel" aria-label="Application brief">
      <SectionHeading kicker="CURRENT OUTPUT">Application brief</SectionHeading>
      {!review && (proposal ? (
        <>
          <div aria-live="polite">
            <span className="badge accent">READY FOR REVIEW</span>
            <BriefDetails brief={proposal} />
          </div>
          <button className="button secondary brief-action" type="button" disabled={waiting}
            onClick={() => changeStage({ source: proposal, draft: proposal, stage: "edit" })}>
            Prepare public brief
          </button>
        </>
      ) : <p className="empty"><Icon name="note" /> The brief will appear here when the agent has enough information.</p>)}
      {review && (
        <>
          <p className="notice"><Icon name="shield" size={16} /> Intended visibility: public GitHub issue. Remove names, secrets, customer information and internal details. The chat transcript is not included.</p>
          {review.stage === "edit" ? (
            <form onSubmit={preview}>
              {review.source !== proposal && (
                <p className="muted" role="status">The conversation has moved on. Your public draft was kept. Review it again before confirming.</p>
              )}
              {proposal && review.source !== proposal && (
                <button className="button text" type="button" disabled={waiting}
                  onClick={() => changeStage({ source: proposal, draft: proposal, stage: "edit" })}>
                  Replace draft with latest proposal
                </button>
              )}
              <fieldset className="brief-fields" disabled={waiting}>
                <legend>Edit public draft</legend>
                <label htmlFor={`${id}-title`}>Public title</label>
                <input id={`${id}-title`} required value={review.draft.title}
                  onChange={(event) => editDraft({ ...review.draft, title: event.target.value })} />
                <label htmlFor={`${id}-goal`}>Public goal</label>
                <textarea id={`${id}-goal`} rows={3} required value={review.draft.goal}
                  onChange={(event) => editDraft({ ...review.draft, goal: event.target.value })} />
                <p className="muted">Include {MIN_CRITERIA} to {MAX_CRITERIA} acceptance criteria.</p>
                {review.draft.acceptance_criteria.map((criterion, index, criteria) => (
                  <div key={index}>
                    <label htmlFor={`${id}-criterion-${index}`}>Acceptance criterion {index + 1}</label>
                    <textarea id={`${id}-criterion-${index}`} rows={2} required value={criterion}
                      onChange={(event) => editDraft({
                        ...review.draft,
                        acceptance_criteria: criteria.map((value, position) => position === index ? event.target.value : value),
                      })} />
                    {criteria.length > MIN_CRITERIA && (
                      <button className="button text" type="button"
                        onClick={() => editDraft({
                          ...review.draft,
                          acceptance_criteria: criteria.filter((_, position) => position !== index),
                        })}>Remove criterion {index + 1}</button>
                    )}
                  </div>
                ))}
                {formError && <p className="error" role="alert">Enter a title, goal and {MIN_CRITERIA} to {MAX_CRITERIA} non-empty criteria.</p>}
                <div className="action-row">
                  <button className="button primary" type="submit">Preview public brief</button>
                  {review.draft.acceptance_criteria.length < MAX_CRITERIA && (
                    <button className="button secondary" type="button"
                      onClick={() => editDraft({ ...review.draft, acceptance_criteria: [...review.draft.acceptance_criteria, ""] })}>
                      Add criterion
                    </button>
                  )}
                </div>
              </fieldset>
            </form>
          ) : (
            <>
              {review.stage === "confirmed" ? (
                <p className="muted" role="status">Brief confirmed for this session only. Nothing was saved or sent to GitHub.</p>
              ) : (
                <p className="muted">Check the exact title, goal and criteria below. Confirming does not publish or create anything.</p>
              )}
              <BriefDetails brief={review.draft} />
              <div className="action-row brief-action">
                {review.stage === "preview" && (
                  <button className="button primary" type="button" disabled={waiting}
                    onClick={() => changeStage({ ...review, stage: "confirmed" })}>Confirm public brief</button>
                )}
                <button className="button secondary" type="button" disabled={waiting}
                  onClick={() => changeStage({ ...review, stage: "edit" })}>Edit public draft</button>
              </div>
            </>
          )}
        </>
      )}
      <p className="panel-note"><Icon name="shield" size={16} /> No catalog check, GitHub work or deployment is triggered here. The portal does not save the conversation or the review.</p>
    </aside>
  );
}
