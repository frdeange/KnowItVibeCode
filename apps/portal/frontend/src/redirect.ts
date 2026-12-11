import { broadcastResponseToMainFrame } from "@azure/msal-browser/redirect-bridge";
import "./style.css";

void broadcastResponseToMainFrame().catch((error: unknown) => {
  const status = document.getElementById("redirect-status");
  if (status) status.textContent = "Sign-in could not be completed. Return to the portal and try again.";
  console.error("Microsoft Entra redirect bridge failed", error instanceof Error ? error.name : "Unknown error");
});
