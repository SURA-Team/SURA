import type { LoginResponseData, LoginUser } from "./login";

const AUTH_SESSION_STORAGE_KEY = "sura.auth.session";

export type StoredAuthSession = {
  accessToken?: string | null;
  refreshToken: string;
  tokenType?: string | null;
  expiresIn?: number;
  refreshExpiresIn?: number;
  sessionExpiresAt?: string;
  sessionExpiresIn?: number;
  activityPromptAfter?: number;
  requiresActivityConfirmation?: boolean;
  user?: LoginUser | null;
};

function canUseStorage() {
  return typeof window !== "undefined" && "localStorage" in window;
}

export function saveAuthSession(session: LoginResponseData) {
  if (!canUseStorage()) {
    return;
  }

  const storedSession: StoredAuthSession = {
    accessToken: session.AccessToken,
    refreshToken: session.RefreshToken,
    tokenType: session.TokenType,
    expiresIn: session.ExpiresIn,
    refreshExpiresIn: session.RefreshExpiresIn,
    sessionExpiresAt: session.SessionExpiresAt,
    sessionExpiresIn: session.SessionExpiresIn,
    activityPromptAfter: session.ActivityPromptAfter,
    requiresActivityConfirmation: session.RequiresActivityConfirmation,
    user: session.User ?? null,
  };

  window.localStorage.setItem(
    AUTH_SESSION_STORAGE_KEY,
    JSON.stringify(storedSession),
  );
}

export function getAuthSession(): StoredAuthSession | null {
  if (!canUseStorage()) {
    return null;
  }

  const rawSession = window.localStorage.getItem(AUTH_SESSION_STORAGE_KEY);

  if (!rawSession) {
    return null;
  }

  try {
    const parsedSession = JSON.parse(rawSession) as StoredAuthSession;

    if (!parsedSession.refreshToken) {
      clearAuthSession();
      return null;
    }

    return parsedSession;
  } catch {
    clearAuthSession();
    return null;
  }
}

export function hasAuthSession() {
  return getAuthSession() !== null;
}

export function updateAuthSessionTokens(session: LoginResponseData) {
  const currentSession = getAuthSession();

  saveAuthSession({
    ...session,
    User: session.User ?? currentSession?.user ?? null,
  });
}

export function clearAuthSession() {
  if (!canUseStorage()) {
    return;
  }

  window.localStorage.removeItem(AUTH_SESSION_STORAGE_KEY);
}
