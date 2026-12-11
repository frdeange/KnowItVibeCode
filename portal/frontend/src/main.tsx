import { createRoot } from "react-dom/client";
import { LocalChat } from "./ScopeChat";
import { Workspace } from "./Workspace";
import "./style.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing portal root element.");

const app = createRoot(root);
if (import.meta.env.MODE === "demo") {
  app.render(<Workspace />);
} else if (import.meta.env.MODE === "local-chat") {
  app.render(<LocalChat />);
} else {
  void import("./SignIn").then(
    ({ SignIn }) => app.render(<SignIn />),
    (error: unknown) => {
      console.error("Could not load portal sign-in", error);
      app.render(<main className="sign-in"><p role="alert">Sign-in could not be loaded. Refresh and try again.</p></main>);
    },
  );
}
