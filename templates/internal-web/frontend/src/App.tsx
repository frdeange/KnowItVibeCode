import { useState } from "react";
import { checkHealth } from "./health";

type Status = { kind: "idle" | "checking" | "ok" | "error"; message: string };

export function App() {
  const [status, setStatus] = useState<Status>({
    kind: "idle",
    message: "Run the connection check to confirm the API is available.",
  });

  async function checkConnection() {
    setStatus({ kind: "checking", message: "Checking API connection..." });
    try {
      await checkHealth();
      setStatus({ kind: "ok", message: "The API is responding." });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unexpected error.";
      setStatus({ kind: "error", message: `Connection failed: ${message}` });
    }
  }

  return (
    <main>
      <header>
        <p className="eyebrow">KNOWITVIBECODE / APPLICATION STARTER</p>
        <h1>Your application starts here.</h1>
        <p className="subtitle">A React frontend and a Python API in one deployable application.</p>
      </header>
      <section aria-labelledby="connection">
        <h2 id="connection">API connection</h2>
        <p role="status" data-status={status.kind}>{status.message}</p>
        <button type="button" disabled={status.kind === "checking"} onClick={checkConnection}>
          Check connection
        </button>
      </section>
    </main>
  );
}
