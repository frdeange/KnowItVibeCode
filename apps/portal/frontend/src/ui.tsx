import type { ReactNode } from "react";

const paths = {
  logo: "M12 2.8 21 8v8l-9 5.2L3 16V8l9-5.2ZM3 8l9 5 9-5m-9 5v8",
  plus: "M12 5v14M5 12h14",
  folder: "M3 6h6l2 2h10v11H3z",
  catalog: "M3 4h7v7H3zM14 4h7v7h-7zM3 15h7v5H3zM14 15h7v5h-7z",
  arrow: "M4 12h15m-6-6 6 6-6 6",
  back: "M20 12H5m6-6-6 6 6 6",
  sparkle: "M12 2c0 6-4 10-10 10 6 0 10 4 10 10 0-6 4-10 10-10-6 0-10-4-10-10Z",
  chevron: "m9 6 6 6-6 6",
  check: "m5 12 4 4L19 6",
  search: "M15.5 15.5 21 21M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Z",
  workflow: "M4 6h7v5H4zM13 14h7v5h-7zM11 8.5h5v5.5M7 11v5.5h6",
  shield: "m12 22 4.5-2.8A8 8 0 0 0 20 12V5l-8-3-8 3v7a8 8 0 0 0 3.5 7.2L12 22Zm-3-10 2 2 4-4",
  code: "m8 6-6 6 6 6m8-12 6 6-6 6m-2-16-4 20",
  screen: "M3 4h18v13H3zM8 21h8m-4-4v4",
  note: "M15 3H5v18h14V7l-4-4zm0 0v5h4M8 12h8m-8 4h6",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Zm-9-5v5l3 2",
};

export function Icon({ name, size = 18 }: { name: keyof typeof paths; size?: number }) {
  return (
    <svg aria-hidden="true" focusable="false" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}

export function Brand() {
  return (
    <div className="brand">
      <span className="brand-mark"><Icon name="logo" size={23} /></span>
      <span><strong>KnowIt</strong><small>BUILD STUDIO</small></span>
    </div>
  );
}

export function SectionHeading({ kicker, children }: { kicker: string; children: ReactNode }) {
  return <header className="section-heading"><span className="eyebrow">{kicker}</span><h2>{children}</h2></header>;
}
