import { useState } from "react";

export function App() {
  const [count, setCount] = useState(0);

  return (
    <main>
      <header>
        <p className="eyebrow">KNOWITVIBECODE / APPLICATION STARTER</p>
        <h1>Your application starts here.</h1>
        <p className="subtitle">A React application that runs entirely in the browser.</p>
      </header>
      <section aria-labelledby="example">
        <h2 id="example">Browser-only example</h2>
        <p role="status">Count: {count}</p>
        <button type="button" onClick={() => setCount((value) => value + 1)}>
          Increment
        </button>
      </section>
    </main>
  );
}
