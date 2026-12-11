import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { clarifyChallenge, MAX_CHAT_LENGTH, MAX_TURNS } from "./scopeApi";
import type { Brief, Message } from "./scopeApi";
import { Brand, Icon, SectionHeading } from "./ui";

type Props = {
  getToken: () => Promise<string>;
  mode: "local" | "employee";
  account?: string;
  leave: () => void;
};

export function ScopeChat({ getToken, account, mode, leave }: Props) {
  const [history, setHistory] = useState<Message[]>([]);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState<Message | null>(null);
  const [error, setError] = useState("");
  const [reset, setReset] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const reachedLimit = history.length >= MAX_TURNS * 2;
  const local = mode === "local";

  useEffect(() => {
    if (history.length || pending) end.current?.scrollIntoView?.({ block: "nearest" });
  }, [history, pending]);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (pending || reachedLimit || !text) return;
    const user: Message = { role: "user", content: text };
    setPending(user);
    setError("");
    try {
      const result = await clarifyChallenge([...history, user], await getToken());
      setHistory([...history, user, { role: "assistant", content: result.reply }]);
      setBrief(result.brief);
      setDraft("");
    } catch (failure) {
      console.error("Could not complete the challenge turn", failure instanceof Error ? failure.name : "Unknown error");
      setError(failure instanceof Error && failure.name === "Error" ? failure.message : "The agent could not respond. Your draft was kept.");
    } finally {
      setPending(null);
    }
  }

  function startOver() {
    setHistory([]);
    setBrief(null);
    setDraft("");
    setError("");
    setReset(false);
    input.current?.focus();
  }

  const transcript = pending ? [...history, pending] : history;
  return (
    <div className="chat-layout">
      <header className="chat-topbar">
        <Brand />
        <div className="action-row"><span className="chat-account">{account ?? "Local access"}</span><button className="button secondary" type="button" disabled={Boolean(pending)} onClick={leave}>{local ? "Lock workspace" : "Sign out"}</button></div>
      </header>
      <main className="chat-main">
        <div className="demo-banner">
          <span className="badge accent">{local ? "LIVE LOCAL TEST" : "EMPLOYEE WORKSPACE"}</span>
          <p>{local ? "Connected to Azure Foundry. Use fictional data only. This local access code is not an Entra sign-in." : "This conversation produces a brief, not an application. Do not include secrets or personal data."}</p>
        </div>
        <div className="chat-grid">
          <section className="panel chat-panel" aria-label="Challenge conversation">
            <header className="chat-title">
              <span className="eyebrow hero-label"><Icon name="sparkle" size={16} /> CHALLENGE CONVERSATION</span>
              <h1>What do you want to build?</h1>
              {history.length === 0 && !pending && <p>Describe a problem at work. The agent will ask questions and use your answers to propose a brief you can review.</p>}
            </header>
            <div className="chat-feed" role="log" aria-label="Messages">
              {transcript.map((message, index) => (
                <article className={`chat-message ${message.role}`} key={index}>
                  <strong>{message.role === "user" ? "You" : "Scope agent"}</strong>
                  <p>{message.content}</p>
                </article>
              ))}
              {pending && <p role="status" className="muted chat-wait"><Icon name="sparkle" size={16} /> The agent is working on your message...</p>}
              <div ref={end} />
            </div>
            {history.length === 0 && !pending && <button className="chip chat-example" type="button" onClick={() => {
              setDraft("I need a browser app where users can select, move and rotate 3D cubes with the mouse.");
              input.current?.focus();
            }}><Icon name="plus" size={14} /> Try the 3D cube challenge</button>}
            <form className="chat-composer" onSubmit={(event) => void send(event)}>
              <label htmlFor="chat-message">{history.length ? "Your reply" : "Describe your challenge"}</label>
              <textarea ref={input} id="chat-message" rows={3} value={draft} onChange={(event) => setDraft(event.target.value)} maxLength={MAX_CHAT_LENGTH} required readOnly={Boolean(pending) || reachedLimit} placeholder={history.length ? "Answer the agent or refine the brief..." : "What problem should the app solve, and for whom?"} />
              {error && <p className="error" role="alert">{error}</p>}
              {reachedLimit && <p className="notice" role="status">This pilot conversation reached its eight-turn limit. Start a new conversation to continue.</p>}
              <div className="action-row composer-actions">
                <button className="button primary" type="submit" disabled={!draft.trim() || Boolean(pending) || reachedLimit}>Send message <Icon name="arrow" size={16} /></button>
                {(history.length > 0 || draft) && !reset && <button className="button text" type="button" disabled={Boolean(pending)} onClick={() => setReset(true)}>Start over</button>}
                {reset && <><button className="button secondary" type="button" disabled={Boolean(pending)} onClick={startOver}>Clear conversation</button><button className="button text" type="button" onClick={() => setReset(false)}>Keep it</button></>}
              </div>
            </form>
          </section>
          <aside className="panel brief-panel" aria-label="Proposed application brief">
            <SectionHeading kicker="CURRENT OUTPUT">Application brief</SectionHeading>
            {brief ? (
              <div aria-live="polite">
                <span className="badge accent">READY FOR REVIEW</span>
                <h3>{brief.title}</h3>
                <p>{brief.goal}</p>
                <h4>Acceptance criteria</h4>
                <ul className="check-list">{brief.acceptance_criteria.map((criterion, index) => <li key={index}><Icon name="check" size={16} />{criterion}</li>)}</ul>
              </div>
            ) : <p className="empty"><Icon name="note" /> The brief will appear here when the agent has enough information.</p>}
            <p className="panel-note"><Icon name="shield" size={16} /> No catalog check, GitHub work or deployment is triggered by this chat. The conversation is not saved by the portal.</p>
          </aside>
        </div>
      </main>
    </div>
  );
}

export function LocalChat() {
  const [draft, setDraft] = useState("");
  const [code, setCode] = useState("");
  if (code) return <ScopeChat mode="local" getToken={() => Promise.resolve(code)} leave={() => setCode("")} />;
  return (
    <main className="sign-in">
      <Brand />
      <section className="panel sign-in-panel">
        <span className="eyebrow hero-label"><Icon name="shield" size={16} /> LOCAL ACCESS</span>
        <h1>Open the live chat</h1>
        <p>Enter the local access code issued for this test instance. This is not your Azure password or token.</p>
        <form className="local-code" onSubmit={(event) => {
          event.preventDefault();
          if (draft.trim().length < 32) return;
          setCode(draft.trim());
          setDraft("");
        }}>
          <label htmlFor="local-code">Local access code</label>
          <input type="password" id="local-code" value={draft} onChange={(event) => setDraft(event.target.value)} autoComplete="off" required minLength={32} />
          <button type="submit" className="button primary">Open chat <Icon name="arrow" size={16} /></button>
        </form>
      </section>
    </main>
  );
}
