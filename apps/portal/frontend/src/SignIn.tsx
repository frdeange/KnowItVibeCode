import { InteractionRequiredAuthError, PublicClientApplication } from "@azure/msal-browser";
import type { AccountInfo } from "@azure/msal-browser";
import { useEffect, useRef, useState } from "react";
import { isGuid, verifyEmployee } from "./employee";
import { ScopeChat } from "./ScopeChat";
import { Brand, Icon } from "./ui";

function getSettings() {
  const { VITE_ENTRA_TENANT_ID: tenant, VITE_ENTRA_PORTAL_CLIENT_ID: client, VITE_ENTRA_API_CLIENT_ID: api } = import.meta.env;
  if (!isGuid(tenant) || !isGuid(client) || !isGuid(api) || client.toLowerCase() === api.toLowerCase()) return null;
  return { tenant, client, scopes: [`api://${api}/access_as_user`] };
}

const settings = getSettings();

export function SignIn() {
  const msal = useRef<PublicClientApplication | null>(null);
  const [profile, setProfile] = useState<{ account: AccountInfo; roles: string[] }>();
  const [pending, setPending] = useState(Boolean(settings));
  const [ready, setReady] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const config = settings;
    if (!config) return;
    let active = true;
    async function initialize() {
      if (!config) return;
      try {
        const app = new PublicClientApplication({
          auth: {
            clientId: config.client,
            authority: `https://login.microsoftonline.com/${config.tenant}`,
            redirectUri: `${window.location.origin}/redirect.html`,
            postLogoutRedirectUri: `${window.location.origin}/`,
          },
          cache: { cacheLocation: "sessionStorage" },
        });
        await app.initialize();
        msal.current = app;
        if (active) setReady(true);
        const result = await app.handleRedirectPromise();
        const account = result?.account ?? app.getActiveAccount();
        if (!account) return;
        const token = result ?? await app.acquireTokenSilent({ account, scopes: config.scopes });
        const employee = await verifyEmployee(token.accessToken, config.tenant);
        if (active) {
          app.setActiveAccount(account);
          setProfile({ account, roles: employee.roles });
        }
      } catch (failure) {
        if (!active) return;
        if (failure instanceof InteractionRequiredAuthError) {
          setError("Your session has expired. Sign in again to continue.");
        } else {
          console.error("Could not verify Entra sign-in", failure instanceof Error ? failure.name : "Unknown error");
          setError(failure instanceof Error && failure.name === "Error" ? failure.message : "Microsoft Entra sign-in could not be completed. Try again.");
        }
      } finally {
        if (active) setPending(false);
      }
    }

    void initialize();
    return () => { active = false; };
  }, []);

  async function startSignIn() {
    if (!settings || !msal.current) return;
    setPending(true);
    setError("");
    try {
      await msal.current.loginRedirect({ scopes: settings.scopes, prompt: "select_account" });
    } catch (failure) {
      console.error("Could not start Entra sign-in", failure instanceof Error ? failure.name : "Unknown error");
      setError("Microsoft Entra sign-in could not be started. Try again.");
      setPending(false);
    }
  }

  async function signOut() {
    if (!msal.current || !profile) return;
    setPending(true);
    setError("");
    try {
      await msal.current.logoutRedirect({ account: profile.account });
      setProfile(undefined);
    } catch (failure) {
      console.error("Could not start Entra sign-out", failure instanceof Error ? failure.name : "Unknown error");
      setError("Sign-out could not be completed. Try again.");
    } finally {
      setPending(false);
    }
  }

  if (profile?.roles.some((role) => role === "Creator" || role === "PlatformOwner")) {
    const account = profile.account;
    return (
      <>
        {error && <p className="error" role="alert">{error}</p>}
        <ScopeChat
          mode="employee"
          account={account.name || account.username}
          leave={() => { if (!pending) void signOut(); }}
          getToken={async () => {
            if (!settings || !msal.current) throw new Error("Sign-in is no longer available.");
            try {
              return (await msal.current.acquireTokenSilent({ account, scopes: settings.scopes })).accessToken;
            } catch (failure) {
              if (failure instanceof InteractionRequiredAuthError) throw new Error("Your session expired. Sign out and sign in again.");
              throw failure;
            }
          }}
        />
      </>
    );
  }

  return (
    <main className="sign-in">
      <Brand />
      <section className="panel sign-in-panel">
        <span className="eyebrow hero-label"><Icon name="shield" size={16} /> EMPLOYEE ACCESS</span>
        <h1>{profile ? "You're signed in" : "Welcome to Build Studio"}</h1>
        {profile ? (
          <>
            <p>Signed in as <strong>{profile.account.name || profile.account.username}</strong>.</p>
            <p>Portal roles: {profile.roles.join(", ")}.</p>
            <p className="notice">Only employees with the Creator or PlatformOwner role can start a challenge conversation.</p>
            <button type="button" className="button secondary" onClick={() => void signOut()} disabled={pending}>Sign out</button>
          </>
        ) : (
          <>
            <p>Use your work account to access the workspace for governed internal apps.</p>
            {settings ? (
              <button type="button" className="button primary" disabled={!ready || pending} onClick={() => void startSignIn()}>
                {pending ? "Checking sign-in..." : "Sign in with Microsoft Entra"} <Icon name="arrow" size={17} />
              </button>
            ) : <p className="error" role="alert">Microsoft Entra sign-in is not configured. Contact your administrator.</p>}
          </>
        )}
        {error && <p className="error" role="alert">{error}</p>}
      </section>
    </main>
  );
}
