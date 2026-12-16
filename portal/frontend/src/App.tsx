import {
  InteractionRequiredAuthError,
  PublicClientApplication,
  type AccountInfo,
} from "@azure/msal-browser";
import { useEffect, useState, type FormEvent } from "react";

const config = __ENTRA_CONFIG__;
const scopes = [`api://${config.apiClientId}/access_as_user`];
const msal = new PublicClientApplication({
  auth: {
    clientId: config.clientId,
    authority: `https://login.microsoftonline.com/${config.tenantId}`,
    redirectUri: window.location.origin,
  },
  cache: { cacheLocation: "sessionStorage" },
});

type State =
  | { kind: "loading" }
  | { kind: "signed-out" }
  | { kind: "ready"; account: AccountInfo }
  | { kind: "denied"; account: AccountInfo }
  | { kind: "error"; message: string; account?: AccountInfo };

type Project = {
  id: string;
  title: string;
  description: string;
  status: string;
  created_at: string;
};

type ProjectsState =
  | { kind: "loading" }
  | { kind: "ready"; projects: Project[] }
  | { kind: "error"; message: string };

function Logo() {
  return (
    <div className="brand">
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24"><path d="M12 2.5 14 9l6.5 3-6.5 2-2 7.5L9.5 14 3 12l6.5-3L12 2.5Z" /></svg>
      </span>
      <span>Vibe<span>Forge</span></span>
    </div>
  );
}

async function acquireAccessToken(account: AccountInfo): Promise<string | undefined> {
  try {
    const result = await msal.acquireTokenSilent({ account, scopes });
    return result.accessToken;
  } catch (error) {
    if (error instanceof InteractionRequiredAuthError) {
      await msal.acquireTokenRedirect({ account, scopes });
      return undefined;
    }
    throw error;
  }
}

async function apiRequest(
  account: AccountInfo,
  url: string,
  init: RequestInit = {},
): Promise<Response | undefined> {
  const token = await acquireAccessToken(account);
  if (!token) return undefined;
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  return fetch(url, { ...init, headers, cache: "no-store" });
}

async function checkAccess(account: AccountInfo): Promise<State> {
  const response = await apiRequest(account, "/api/me");
  if (!response) return { kind: "loading" };
  if (response.status === 403) return { kind: "denied", account };
  if (!response.ok) {
    return { kind: "error", account, message: `We couldn't verify access (HTTP ${response.status}). Please try again.` };
  }
  return { kind: "ready", account };
}

let startup: Promise<State> | undefined;

function initializeSession(): Promise<State> {
  startup ??= (async () => {
    await msal.initialize();
    const result = await msal.handleRedirectPromise();
    const account = result?.account ?? msal.getActiveAccount() ?? msal.getAllAccounts()[0];
    if (!account) return { kind: "signed-out" };
    msal.setActiveAccount(account);
    return checkAccess(account);
  })();
  return startup;
}

export default function App() {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [projectsState, setProjectsState] = useState<ProjectsState>({ kind: "loading" });
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [formOpen, setFormOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");

  useEffect(() => {
    let active = true;
    async function initialize() {
      try {
        const next = await initializeSession();
        if (active) setState(next);
      } catch {
        if (active) setState({
          kind: "error",
          account: msal.getActiveAccount() ?? undefined,
          message: "We couldn't connect or sign you in. Please try again.",
        });
      }
    }
    void initialize();
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (state.kind !== "ready") return;
    let active = true;
    setProjectsState({ kind: "loading" });
    void (async () => {
      try {
        const response = await apiRequest(state.account, "/api/projects");
        if (!response) return;
        if (!response.ok) throw new Error(`Request failed with HTTP ${response.status}.`);
        const projects: Project[] = await response.json();
        if (active) setProjectsState({ kind: "ready", projects });
      } catch {
        if (active) {
          setProjectsState({
            kind: "error",
            message: "We couldn't load your projects. Please try again.",
          });
        }
      }
    })();
    return () => { active = false; };
  }, [state, loadAttempt]);

  async function signIn() {
    try {
      await msal.loginRedirect({ scopes });
    } catch {
      setState({ kind: "error", message: "Sign-in couldn't be started. Please try again." });
    }
  }

  async function signOut(account?: AccountInfo) {
    try {
      await msal.logoutRedirect({ account: account ?? msal.getActiveAccount() });
    } catch {
      setState({ kind: "error", account, message: "Sign-out couldn't be completed. Please try again." });
    }
  }

  async function createProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (state.kind !== "ready") return;
    setSaving(true);
    setSaveError("");
    try {
      const response = await apiRequest(state.account, "/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description }),
      });
      if (!response) return;
      if (!response.ok) throw new Error(`Request failed with HTTP ${response.status}.`);
      const project: Project = await response.json();
      setProjectsState((current) => current.kind === "ready"
        ? { kind: "ready", projects: [project, ...current.projects] }
        : { kind: "ready", projects: [project] });
      setTitle("");
      setDescription("");
      setFormOpen(false);
    } catch {
      setSaveError("We couldn't save this draft. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  if (state.kind !== "ready") {
    return (
      <div className="auth-page">
        <header><Logo /></header>
        <main className="auth-card" aria-live="polite">
          <div className="eyebrow">YOUR SPACE TO CREATE</div>
          <h1>{state.kind === "denied" ? "Access not available" : "Ideas have a place to begin."}</h1>
          {state.kind === "loading" && <p>Checking your access…</p>}
          {state.kind === "signed-out" && <>
            <p>Sign in with your organization account to enter the VibeForge pilot.</p>
            <button className="button primary" onClick={() => void signIn()}>Sign in with Microsoft <span aria-hidden="true">↗</span></button>
          </>}
          {state.kind === "denied" && <>
            <p>Your account is not authorized for the pilot, or its group membership could not be verified. Contact your administrator.</p>
            <button className="button" onClick={() => void signOut(state.account)}>Sign out</button>
          </>}
          {state.kind === "error" && <>
            <p role="alert">{state.message}</p>
            <button className="button" onClick={() => window.location.reload()}>Try again</button>
            {state.account && <button className="button text" onClick={() => void signOut(state.account)}>Sign out</button>}
          </>}
        </main>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="topbar">
        <Logo />
        <div className="top-actions">
          <span className="pilot-badge"><span /> Pilot workspace</span>
          <span className="account-name">{state.account.name || state.account.username}</span>
          <button className="button compact" onClick={() => void signOut(state.account)}>Sign out</button>
        </div>
      </header>
      <main className="content">
        <div className="intro">
          <div><div className="eyebrow">YOUR WORKSPACE</div><h1>Good ideas start here.</h1><p className="lead">A little space for the things you want to make better.</p></div>
        </div>
        <section className="feature">
          <div className="feature-copy">
            <div className="feature-label">THINK IT. SHAPE IT. MAKE IT.</div>
            <h2>Big ideas start <em>small.</em></h2>
            <p>Turn an everyday challenge into something useful, with the right support along the way.</p>
            <button className="button feature-button" onClick={() => setFormOpen(true)}>Start a project <span aria-hidden="true">↗</span></button>
          </div>
          <div className="feature-art" aria-hidden="true">
            <div className="art-disc" />
            <div className="art-sheet"><b>THE IDEA</b><i /><i /><i className="short" /><div className="paper-check">✳ &nbsp; START HERE</div></div>
            <div className="art-stamp">MADE<br />FOR IDEAS</div>
            <div className="art-note">✦ &nbsp; What if?</div>
          </div>
        </section>
        <section className="projects" aria-labelledby="projects-title">
          <div className="section-heading">
            <div><h2 id="projects-title">My projects</h2><p>Your ideas, all in one place.</p></div>
            <button className="button compact" onClick={() => setFormOpen(true)}>New project <span aria-hidden="true">+</span></button>
          </div>
          {formOpen && <form className="project-form" onSubmit={(event) => void createProject(event)}>
            <label htmlFor="project-title">Project name</label>
            <input id="project-title" value={title} onChange={(event) => setTitle(event.target.value)} maxLength={120} required autoFocus />
            <label htmlFor="project-description">What would you like to improve?</label>
            <textarea id="project-description" value={description} onChange={(event) => setDescription(event.target.value)} maxLength={4000} rows={3} />
            {saveError && <p className="form-error" role="alert">{saveError}</p>}
            <div className="form-actions">
              <button className="button" type="button" onClick={() => { setFormOpen(false); setSaveError(""); }}>Cancel</button>
              <button className="button primary" type="submit" disabled={saving}>{saving ? "Saving…" : "Save draft"}</button>
            </div>
          </form>}
          {projectsState.kind === "loading" && <div className="empty" aria-live="polite"><p>Loading your projects…</p></div>}
          {projectsState.kind === "error" && <div className="empty"><div><h3>Projects unavailable</h3><p>{projectsState.message}</p><button className="button compact" onClick={() => setLoadAttempt((attempt) => attempt + 1)}>Try again</button></div></div>}
          {projectsState.kind === "ready" && projectsState.projects.length === 0 && <div className="empty">
            <div className="empty-icon" aria-hidden="true">✳</div>
            <div><h3>Your first idea starts here</h3><p>Create a private draft. Only you can see your projects.</p></div>
          </div>}
          {projectsState.kind === "ready" && projectsState.projects.length > 0 && <ul className="project-list">
            {projectsState.projects.map((project) => <li className="project-card" key={project.id}>
              <div><h3>{project.title}</h3>{project.description && <p>{project.description}</p>}</div>
              <span className="status-badge">{project.status}</span>
            </li>)}
          </ul>}
        </section>
        <p className="footer-note">Built for ideas, with your organization in mind.</p>
      </main>
    </div>
  );
}
