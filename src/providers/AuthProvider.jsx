import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { router } from "expo-router";
import { login as requestLogin } from "../services/auth/auth-service";
import {
  isLocalSessionActive,
  markSessionStarted,
  resetSessionActivity,
} from "../services/auth/session-activity";
import {
  attemptSessionResume,
  RESUME_MESSAGES,
  RESUME_OUTCOMES,
  RESUME_STATUS,
} from "../services/auth/session-resume";
import { setAuthenticationRecoveryHandler } from "../services/http/client";
import { ensureFreshInstallState } from "../services/storage/install-marker";
import {
  clearSession,
  restoreSession,
  saveSession,
} from "../services/storage/token-storage";

export const AuthContext = createContext(null);

/**
 * `isReadyToResume` adia a retomada da abertura (e a solicitação nativa de
 * desbloqueio) até a animação de abertura sair da frente.
 */
export default function AuthProvider({ children, isReadyToResume = true }) {
  const [session, setSession] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isRestoringSession, setIsRestoringSession] = useState(true);
  const [hasStoredSession, setHasStoredSession] = useState(false);
  const [resumeStatus, setResumeStatus] = useState(null);
  // `{ id, message }`: o `id` muda a cada retomada que falha, para a tela de
  // acesso abrir o login de novo mesmo quando a mensagem se repete.
  const [loginNotice, setLoginNotice] = useState(null);

  const sessionRef = useRef(null);
  const loginNoticeCountRef = useRef(0);
  const resumeInProgressRef = useRef(null);
  const pendingResumeActionRef = useRef(null);
  const hasStartedOpeningResumeRef = useRef(false);

  const applySession = useCallback((nextSession) => {
    sessionRef.current = nextSession;
    setSession(nextSession);
  }, []);

  const endSession = useCallback(
    (notice) => {
      resetSessionActivity();
      applySession(null);
      setIsAuthenticated(false);
      if (notice) {
        loginNoticeCountRef.current += 1;
        setLoginNotice({ id: loginNoticeCountRef.current, message: notice });
      } else {
        setLoginNotice(null);
      }
    },
    [applySession],
  );

  // Fluxo de retomada (Especificação de UX/UI — Retomada de Acesso, 4.1 a 4.8).
  // Uma só retomada por vez: chamadas simultâneas recebem a mesma promessa,
  // com um único desbloqueio e uma única renovação (TASK-AUTH-019, critério 8).
  const resumeAccess = useCallback(
    ({ requireUnlock = true } = {}) => {
      if (resumeInProgressRef.current) return resumeInProgressRef.current;

      const waitForUserAction = () =>
        new Promise((resolve) => {
          pendingResumeActionRef.current = resolve;
        });

      async function run() {
        for (;;) {
          setResumeStatus(requireUnlock ? RESUME_STATUS.UNLOCKING : null);

          // A renovação silenciosa, com a sessão ainda ativa, não mostra nada.
          const result = await attemptSessionResume({
            requireUnlock,
            onRenewalStart: requireUnlock
              ? () => setResumeStatus(RESUME_STATUS.RENEWING)
              : undefined,
          });

          if (result.outcome === RESUME_OUTCOMES.RESUMED) {
            applySession(result.session);
            setIsAuthenticated(true);
            setLoginNotice(null);
            setResumeStatus(null);
            return true;
          }

          if (result.outcome === RESUME_OUTCOMES.OFFLINE) {
            // "Tentar novamente" recomeça pelo desbloqueio (4.4).
            setResumeStatus(RESUME_STATUS.OFFLINE);
            await waitForUserAction();
            requireUnlock = true;
            continue;
          }

          if (result.outcome === RESUME_OUTCOMES.CONNECTION_LOST) {
            setResumeStatus(RESUME_STATUS.CONNECTION_LOST);
            await waitForUserAction();
          }

          endSession(RESUME_MESSAGES.LOGIN_REQUIRED);
          setResumeStatus(null);
          return false;
        }
      }

      resumeInProgressRef.current = run().finally(() => {
        resumeInProgressRef.current = null;
      });
      return resumeInProgressRef.current;
    },
    [applySession, endSession],
  );

  const handleResumeAction = useCallback(() => {
    const resolve = pendingResumeActionRef.current;
    pendingResumeActionRef.current = null;
    resolve?.();
  }, []);

  // Abertura do app: apaga o que sobrou de uma instalação anterior e verifica se
  // há refresh token para retomar (ADR-005, "Retorno sem digitar a senha").
  useEffect(() => {
    let isMounted = true;

    ensureFreshInstallState()
      .catch(() => {})
      .then(() => restoreSession())
      .then((storedSession) => {
        if (isMounted) setHasStoredSession(Boolean(storedSession));
      })
      .catch(() => {})
      .finally(() => {
        if (isMounted) setIsRestoringSession(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    if (isRestoringSession || !hasStoredSession || !isReadyToResume) return;
    if (hasStartedOpeningResumeRef.current) return;

    hasStartedOpeningResumeRef.current = true;
    resumeAccess({ requireUnlock: true }).then((resumed) => {
      if (resumed) router.replace("/home");
    });
  }, [hasStoredSession, isReadyToResume, isRestoringSession, resumeAccess]);

  // HTTP 401 numa chamada autenticada: com a sessão local ativa, renova sem
  // desbloqueio; encerrada, entra no fluxo de retomada (decisões 1 e 4 do plano).
  useEffect(
    () =>
      setAuthenticationRecoveryHandler(() =>
        resumeAccess({
          requireUnlock: !isLocalSessionActive(sessionRef.current),
        }),
      ),
    [resumeAccess],
  );

  const signIn = useCallback(
    async (credentials) => {
      const nextSession = await requestLogin(credentials);
      await saveSession(nextSession);
      markSessionStarted();
      applySession(nextSession);
      setIsAuthenticated(true);
      setLoginNotice(null);
      return nextSession;
    },
    [applySession],
  );

  // Logout apaga os tokens, mas não o identificador de dispositivo.
  const signOut = useCallback(async () => {
    await clearSession();
    endSession(null);
  }, [endSession]);

  const contextValue = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      isAuthenticated: isAuthenticated && Boolean(session?.accessToken),
      isRestoringSession,
      resumeStatus,
      loginNotice,
      onResumeAction: handleResumeAction,
      signIn,
      signOut,
    }),
    [
      handleResumeAction,
      isAuthenticated,
      isRestoringSession,
      loginNotice,
      resumeStatus,
      session,
      signIn,
      signOut,
    ],
  );

  return (
    <AuthContext.Provider value={contextValue}>{children}</AuthContext.Provider>
  );
}
