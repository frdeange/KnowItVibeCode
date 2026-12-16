import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  catalog, examples, findMatches, MAX_CHALLENGE, MAX_JUSTIFICATION, MIN_CHALLENGE,
  newProject, projectTitle, proposedWork, readProjects, reviewProject, reviseProject, statusLabel, writeProjects,
} from "./demo";
import type { Project, ProjectAction } from "./demo";
import { Brand, Icon, SectionHeading } from "./ui";

type View = { page: "new" | "projects" | "catalog" } | { page: "project"; id: string };
const navigation = [
  { page: "new", label: "New challenge", icon: "plus" },
  { page: "projects", label: "My projects", icon: "folder" },
  { page: "catalog", label: "App catalog", icon: "catalog" },
] as const;
const workflow = [
  { label: "Define the challenge", detail: "Describe the problem and review the scope.", icon: "note" },
  { label: "Check for reuse", detail: "Look for an app that already solves it.", icon: "search" },
  { label: "Build and validate", detail: "Track planned work and engineering checks.", icon: "code" },
  { label: "Preview and approve", detail: "Try a preview before requesting publication.", icon: "shield" },
] as const;
const formatDate = new Intl.DateTimeFormat("en", { dateStyle: "medium" });

function loadHistory(): { projects: Project[]; error: string | null } {
  try {
    return { projects: readProjects(window.localStorage), error: null };
  } catch (error) {
    console.error("Could not read local demo history", error);
    return { projects: [], error: "Local project history could not be read. Saving is disabled to avoid overwriting it." };
  }
}

function ProjectList({ projects, open }: { projects: Project[]; open: (id: string) => void }) {
  if (!projects.length) return <p className="empty"><Icon name="folder" /> No projects yet. Your saved challenges will appear here.</p>;
  return (
    <ul className="project-list">
      {projects.map((project) => (
        <li key={project.id}>
          <button type="button" className="project-row" onClick={() => open(project.id)}>
            <span className="icon-tile"><Icon name="folder" /></span>
            <span className="row-label"><strong>{projectTitle(project.challenge)}</strong><small>{formatDate.format(new Date(project.createdAt))}</small></span>
            <span className="badge">{statusLabel[project.decision.kind]}</span>
            <Icon name="chevron" size={16} />
          </button>
        </li>
      ))}
    </ul>
  );
}

function ProjectDetail({ project, onDecision, onRevise }: {
  project: Project;
  onDecision: (action: ProjectAction) => void;
  onRevise: (text: string) => boolean;
}) {
  const [revision, setRevision] = useState<string | null>(null);
  const [exception, setException] = useState(false);
  const [reason, setReason] = useState("");
  const matches = findMatches(project.challenge);
  const decision = project.decision;
  const reuseApp = decision.kind === "reuse" ? catalog.find((item) => item.id === decision.catalogId) : undefined;
  const work = proposedWork(project.challenge);

  return (
    <div className="content-grid">
      <div className="stack">
        <section className="panel">
          <div className="section-row">
            <SectionHeading kicker="01 / CHALLENGE">Proposed scope</SectionHeading>
            {decision.kind === "draft" && revision === null && <button className="button text" type="button" onClick={() => setRevision(project.challenge)}>Edit challenge</button>}
          </div>
          {revision === null ? (
            <p className="challenge-quote">{project.challenge}</p>
          ) : (
            <form className="revision" onSubmit={(event) => {
              event.preventDefault();
              if (onRevise(revision)) {
                setRevision(null);
                setException(false);
                setReason("");
              }
            }}>
              <label htmlFor="revision">Update the challenge</label>
              <textarea id="revision" rows={4} value={revision} onChange={(event) => setRevision(event.target.value)} required minLength={MIN_CHALLENGE} maxLength={MAX_CHALLENGE} />
              <div className="action-row"><button type="submit" className="button primary">Save and recheck catalog</button><button type="button" className="button text" onClick={() => setRevision(null)}>Cancel</button></div>
            </form>
          )}
          <p className="muted">These are sample requirements for the demo, not an AI-generated brief.</p>
          <ul className="check-list">{work.map((item) => <li key={item}><Icon name="check" size={16} />{item}</li>)}</ul>
        </section>
        <section className="panel">
          <SectionHeading kicker="02 / REUSE CHECK">Catalog results</SectionHeading>
          <p className="muted">This demo checks keywords against a sample catalog. It does not search the organization.</p>
          {matches.length ? (
            <ul className="match-list">
              {matches.map((item) => (
                <li key={item.id}>
                  <div className="match-heading"><strong>{item.title}</strong><span className="badge accent">Possible duplicate</span></div>
                  <p>{item.reason}</p>
                  <small>Sample owner: {item.owner}</small>
                  {decision.kind === "draft" && <button className="button secondary" type="button" disabled={revision !== null} onClick={() => onDecision({ type: "reuse", catalogId: item.id })}>Choose reuse</button>}
                </li>
              ))}
            </ul>
          ) : <p className="notice"><Icon name="check" /> No matches in the sample catalog.</p>}
          {decision.kind === "draft" && !matches.length && (
            <button type="button" className="button primary" disabled={revision !== null} onClick={() => onDecision({ type: "confirm" })}>
              Confirm scope <Icon name="arrow" size={16} />
            </button>
          )}
          {decision.kind === "draft" && matches.length > 0 && revision === null && (
            exception ? (
              <form className="exception" onSubmit={(event) => {
                event.preventDefault();
                onDecision({ type: "request-review", reason });
              }}>
                <label htmlFor="exception">Why doesn't the existing app meet your needs?</label>
                <textarea id="exception" rows={3} value={reason} onChange={(event) => setReason(event.target.value)} required minLength={MIN_CHALLENGE} maxLength={MAX_JUSTIFICATION} />
                <div className="action-row">
                  <button type="submit" className="button primary">Record review request</button>
                  <button type="button" className="button text" onClick={() => setException(false)}>Cancel</button>
                </div>
              </form>
            ) : <button type="button" className="button secondary" onClick={() => setException(true)}>Explain why a new app is needed</button>
          )}
          {decision.kind === "reuse" && <p className="notice" role="status"><Icon name="check" /> Reuse selected: {reuseApp?.title}. No app or access request was created.</p>}
          {decision.kind === "review" && (
            <div className="notice" role="status">
              <Icon name="clock" />
              <div><strong>Review requested in this demo.</strong><p>{decision.reason}</p><small>No reviewer was notified. Building stays blocked.</small></div>
            </div>
          )}
          {decision.kind === "planned" && <p className="notice" role="status"><Icon name="check" /> Scope confirmed. The draft task list is ready to review.</p>}
        </section>
      </div>
      <aside className="stack" aria-label="Delivery status">
        <section className="panel">
          <SectionHeading kicker="03 / DELIVERY">Planned work</SectionHeading>
          <p className="muted">The organization selects the stack. This demo shows the <code>internal-web@1</code> profile.</p>
          {decision.kind === "planned" ? (
            <ol className="task-list">
              {work.map((item, index) => <li key={item}><span className="task-number">{String(index + 1).padStart(2, "0")}</span><span>{item}<small>Planned</small></span></li>)}
            </ol>
          ) : <p className="empty"><Icon name="workflow" /> {decision.kind === "draft" ? "Confirm scope to see the draft task list." : "No new work is planned for this decision."}</p>}
          <p className="panel-note">No GitHub repository, issue or PR has been created.</p>
        </section>
        <section className="panel">
          <SectionHeading kicker="04 / RELEASE">Preview &amp; approval</SectionHeading>
          <p className="empty"><Icon name="screen" /> No preview has been deployed.</p>
          <p className="panel-note">An approved build must be available for preview before corporate publication can be requested.</p>
        </section>
      </aside>
    </div>
  );
}

export function Workspace() {
  const [history, setHistory] = useState(loadHistory);
  const [view, setView] = useState<View>({ page: "new" });
  const [challenge, setChallenge] = useState("");
  const [error, setError] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const project = view.page === "project" ? history.projects.find((item) => item.id === view.id) : undefined;

  useEffect(() => {
    if (view.page !== "new") heading.current?.focus();
    window.scrollTo(0, 0);
  }, [view]);

  function navigate(next: View) {
    setError("");
    setView(next);
  }

  function save(projects: Project[]): boolean {
    try {
      writeProjects(window.localStorage, projects);
    } catch (failure) {
      console.error("Could not save local demo history", failure);
      setError("This browser could not save the project. Your current entry has not been discarded.");
      return false;
    }
    setHistory({ projects, error: null });
    return true;
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (history.error) return;
    try {
      const next = newProject(challenge);
      if (save([next, ...history.projects])) {
        setChallenge("");
        navigate({ page: "project", id: next.id });
      }
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "The challenge could not be saved.");
    }
  }

  function updateProject(update: () => Project): boolean {
    if (history.error) return false;
    setError("");
    try {
      const next = update();
      return save(history.projects.map((item) => item.id === next.id ? next : item));
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "The project could not be updated.");
      return false;
    }
  }

  const currentPage = view.page === "project" ? "projects" : view.page;
  const currentLabel = navigation.find((item) => item.page === currentPage)?.label;
  function openProject(id: string) { navigate({ page: "project", id }); }

  return (
    <div className="layout">
      <a className="skip-link" href="#main">Skip to content</a>
      <aside className="sidebar">
        <Brand />
        <nav className="navigation" aria-label="Workspace">
          <span className="eyebrow nav-label">WORKSPACE</span>
          {navigation.map((item) => (
            <button key={item.page} type="button" aria-current={currentPage === item.page ? "page" : undefined} onClick={() => navigate({ page: item.page })}>
              <Icon name={item.icon} size={19} /><span>{item.label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-note"><Icon name="shield" size={17} /><span><strong>Built to a standard</strong><small>Governed internal apps</small></span></div>
      </aside>
      <div className="workspace">
        <header className="topbar"><span className="breadcrumb">Build Studio <Icon name="chevron" size={14} /> <strong>{currentLabel}</strong></span><span className="demo-user"><span aria-hidden="true">DU</span> Demo workspace</span></header>
        <main className="main" id="main" tabIndex={-1}>
          <div className="demo-banner"><span className="badge accent">LOCAL DEMO</span><p>Sample catalog and workflow. Drafts stay in this browser; no work is sent to Entra, GitHub or Azure.</p></div>
          {(error || history.error) && <p className="error" role="alert">{error || history.error}</p>}
          {view.page === "new" && (
            <>
              <section className="hero">
                <div>
                  <span className="eyebrow hero-label"><Icon name="sparkle" size={16} /> APPLICATION WORKSPACE</span>
                  <h1 ref={heading} tabIndex={-1}>What do you want to build?</h1>
                  <p>Describe a problem at work. Start a brief, check for existing apps and see what it takes to bring your idea to life.</p>
                </div>
                <div className="hero-art" aria-hidden="true"><span className="art-card art-note"><Icon name="note" size={27} /></span><span className="art-line" /><span className="art-card art-cube"><Icon name="logo" size={49} /></span><span className="art-line" /><span className="art-card art-shield"><Icon name="shield" size={26} /></span></div>
              </section>
              <div className="content-grid">
                <div className="stack">
                  <section className="panel intake">
                    <SectionHeading kicker="START HERE">Describe your challenge</SectionHeading>
                    <form onSubmit={submit}>
                      <label htmlFor="challenge">What problem should the app solve?</label>
                      <textarea ref={input} id="challenge" rows={5} value={challenge} onChange={(event) => setChallenge(event.target.value)} minLength={MIN_CHALLENGE} maxLength={MAX_CHALLENGE} required placeholder="Example: Our team needs a way to reserve shared equipment and see what is available." aria-describedby="challenge-help" />
                      <div className="field-meta"><small id="challenge-help">Include who it helps and what they should be able to do. Use sample data only.</small><small>{challenge.length}/{MAX_CHALLENGE}</small></div>
                      <div className="action-row">
                        <button className="button primary" type="submit" disabled={Boolean(history.error)}>Create challenge <Icon name="arrow" size={17} /></button>
                        <span className="muted">Saves a draft locally</span>
                      </div>
                    </form>
                    <div className="examples"><span>Try an example</span><div>
                      {examples.map((item) => (
                        <button className="chip" type="button" key={item.title} onClick={() => {
                          setChallenge(item.text);
                          setError("");
                          input.current?.focus();
                        }}><Icon name="plus" size={14} /> {item.title}</button>
                      ))}
                    </div></div>
                  </section>
                  <section className="panel">
                    <div className="section-row"><SectionHeading kicker="PICK UP WHERE YOU LEFT OFF">Recent projects</SectionHeading>{history.projects.length > 0 && <button type="button" className="button text" onClick={() => navigate({ page: "projects" })}>View all <Icon name="arrow" size={15} /></button>}</div>
                    <ProjectList projects={history.projects.slice(0, 3)} open={openProject} />
                  </section>
                </div>
                <aside className="stack" aria-label="About the process">
                  <section className="panel process">
                    <SectionHeading kicker="THE WORKFLOW">From idea to app</SectionHeading>
                    <ol className="steps">{workflow.map((item, index) => (
                      <li key={item.label}><span className={`icon-tile${index === 0 ? " active" : ""}`}><Icon name={item.icon} /></span><span><strong>{item.label}</strong><small>{item.detail}</small></span></li>
                    ))}</ol>
                    <p className="panel-note"><Icon name="shield" size={16} /> Corporate publication requires human approval.</p>
                  </section>
                </aside>
              </div>
            </>
          )}
          {view.page === "projects" && (
            <>
              <header className="page-heading"><span className="eyebrow">YOUR WORKSPACE</span><h1 ref={heading} tabIndex={-1}>My projects</h1><p>Reopen a saved challenge or check a decision. This history belongs to this browser, not an Entra account.</p></header>
              <section className="panel">
                <div className="section-row"><SectionHeading kicker="LOCAL HISTORY">Saved challenges</SectionHeading><button className="button secondary" type="button" onClick={() => navigate({ page: "new" })}><Icon name="plus" size={16} /> New challenge</button></div>
                <ProjectList projects={history.projects} open={openProject} />
              </section>
            </>
          )}
          {view.page === "catalog" && (
            <>
              <header className="page-heading"><span className="eyebrow">REUSE FIRST</span><h1 ref={heading} tabIndex={-1}>App catalog</h1><p>Browse the sample apps used in the demo's reuse check. These entries are not connected to corporate apps.</p></header>
              <div className="catalog-grid">{catalog.map((item) => (
                <article className="panel catalog-card" key={item.id}>
                  <span className="icon-tile active"><Icon name="catalog" /></span><span className="badge">Sample app</span>
                  <h2>{item.title}</h2><p>{item.description}</p><small>Sample owner: {item.owner}</small>
                </article>
              ))}</div>
            </>
          )}
          {view.page === "project" && (
            project ? (
              <>
                <button className="button text back" type="button" onClick={() => navigate({ page: "projects" })}><Icon name="back" size={17} /> My projects</button>
                <header className="page-heading"><span className="eyebrow">PROJECT BRIEF</span><h1 ref={heading} tabIndex={-1}>{projectTitle(project.challenge)}</h1><span className="badge accent">{statusLabel[project.decision.kind]}</span></header>
                <ProjectDetail key={project.id} project={project} onDecision={(action) => updateProject(() => reviewProject(project, action))} onRevise={(text) => updateProject(() => reviseProject(project, text))} />
              </>
            ) : <p role="alert" className="error">This project could not be found in local history.</p>
          )}
        </main>
      </div>
    </div>
  );
}
