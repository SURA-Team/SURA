import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import { login as requestLogin } from "../services/auth/auth-service";
import {
  clearSession,
  restoreSession,
  saveSession,
} from "../services/storage/token-storage";

export const AuthContext = createContext(null);

export default function AuthProvider({ children }) {
  const [session, setSession] = useState(null);
  // Uma sessão armazenada não deve pular a tela inicial de login.
  const [hasSignedIn, setHasSignedIn] = useState(false);
  const [isRestoringSession, setIsRestoringSession] = useState(true);

  useEffect(() => {
    let isMounted = true;

    restoreSession()
      .then((storedSession) => {
        if (isMounted) setSession(storedSession);
      })
      .catch(() => {
        if (isMounted) setSession(null);
      })
      .finally(() => {
        if (isMounted) setIsRestoringSession(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  const signIn = useCallback(async (credentials) => {
    const nextSession = await requestLogin(credentials);
    await saveSession(nextSession);
    setSession(nextSession);
    setHasSignedIn(true);
    return nextSession;
  }, []);

  const signOut = useCallback(async () => {
    await clearSession();
    setSession(null);
    setHasSignedIn(false);
  }, []);

  const contextValue = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      isAuthenticated: hasSignedIn && Boolean(session?.accessToken),
      isRestoringSession,
      signIn,
      signOut,
    }),
    [hasSignedIn, isRestoringSession, session, signIn, signOut],
  );

  return (
    <AuthContext.Provider value={contextValue}>{children}</AuthContext.Provider>
  );
}
