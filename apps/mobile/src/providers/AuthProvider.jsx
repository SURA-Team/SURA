import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { router } from "expo-router";
import { AppState } from "react-native";
import {
  ACCESS_STAGE,
  entryRouteFor,
  resolveAccessStage,
} from "../services/auth/access-stage";
import {
  changePassword as requestPasswordChange,
  login as requestLogin,
} from "../services/auth/auth-service";
import { clearSearchOrigin } from "../features/chat/search-origin";
import { clearRejectedPhotoNotices } from "../features/first-access/rejected-photo-notice";
import { revokeServerSession } from "../services/auth/session-logout";
import { clearTaskCache } from "../features/tasks/task-cache";
import { resetUploadPolicyCache } from "../services/files/files-service";
import {
  isPushDeviceRegistered,
  unregisterPushDevice,
} from "../services/notifications/push-registration";
import {
  isLocalSessionActive,
  markSessionStarted,
  resetSessionActivity,
} from "../services/auth/session-activity";
import {
  attemptSessionResume,
  RESUME_OUTCOMES,
  RESUME_STATUS,
} from "../services/auth/session-resume";
import {
  setAuthenticationRecoveryHandler,
  setSessionEndedHandler,
} from "../services/http/client";
import {
  clearAllDrafts,
  clearDraftsExceptUser,
  sweepExpiredDrafts,
} from "../services/drafts/draft-cleanup";
import { ensureFreshInstallState } from "../services/storage/install-marker";
import {
  clearSession,
  restoreSession,
  saveSession,
} from "../services/storage/token-storage";

export const AuthContext = createContext(null);

// `isReadyToResume`: só pede o desbloqueio depois da animação de abertura.
export default function AuthProvider({ children, isReadyToResume = true }) {
  const [session, setSession] = useState(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isRestoringSession, setIsRestoringSession] = useState(true);
  const [hasStoredSession, setHasStoredSession] = useState(false);
  const [resumeStatus, setResumeStatus] = useState(null);
  // { id }: volta ao login sem a pessoa pedir. O id novo faz o login abrir de novo.
  const [loginNotice, setLoginNotice] = useState(null);
  // Troca de senha e autocadastro pendentes bloqueiam o restante do app.
  const [accessStage, setAccessStage] = useState(ACCESS_STAGE.READY);

  const sessionRef = useRef(null);
  // Espelha `accessStage` para quem precisa dele fora da renderização (a
  // navegação depois da retomada).
  const accessStageRef = useRef(ACCESS_STAGE.READY);
  // Senha temporária digitada no login: vai como senha atual na troca
  // obrigatória (FEAT-AUTH-009). Só em memória, nunca gravada.
  const temporaryPasswordRef = useRef(null);
  const loginNoticeCountRef = useRef(0);
  const resumeInProgressRef = useRef(null);
  const pendingResumeActionRef = useRef(null);
  const hasStartedOpeningResumeRef = useRef(false);
  // Muda a cada logout: a retomada iniciada antes dele é descartada.
  const sessionGenerationRef = useRef(0);

  const applySession = useCallback((nextSession) => {
    sessionRef.current = nextSession;
    setSession(nextSession);
  }, []);

  const applyAccessStage = useCallback((nextStage) => {
    accessStageRef.current = nextStage;
    setAccessStage(nextStage);
  }, []);

  const endSession = useCallback(
    ({ openLogin = false } = {}) => {
      resetSessionActivity();
      // A política de envio é da sessão: outra pessoa pode entrar depois.
      resetUploadPolicyCache();
      // Os últimos dados das tarefas também (SPEC-037, TAR 37.06).
      clearTaskCache();
      // E o que a busca de mensagens guardou, que pode ser o nome de um colega (AJUSTE-038).
      clearSearchOrigin();
      applySession(null);
      setIsAuthenticated(false);
      applyAccessStage(ACCESS_STAGE.READY);
      temporaryPasswordRef.current = null;
      if (openLogin) {
        loginNoticeCountRef.current += 1;
        setLoginNotice({ id: loginNoticeCountRef.current });
      } else {
        setLoginNotice(null);
      }
    },
    [applyAccessStage, applySession],
  );

  // Uma retomada por vez: chamadas simultâneas recebem a mesma promessa.
  const resumeAccess = useCallback(
    ({ requireUnlock = true } = {}) => {
      if (resumeInProgressRef.current) return resumeInProgressRef.current;

      const waitForUserAction = () =>
        new Promise((resolve) => {
          pendingResumeActionRef.current = resolve;
        });

      const generation = sessionGenerationRef.current;
      const isStale = () => sessionGenerationRef.current !== generation;

      // Houve logout durante a retomada: o armazenamento volta a refletir o
      // estado atual, porque a renovação pode ter gravado tokens depois dele.
      async function discardStaleResume() {
        const currentSession = sessionRef.current;
        await (currentSession ? saveSession(currentSession) : clearSession()).catch(
          () => {},
        );
        return false;
      }

      async function run() {
        for (;;) {
          setResumeStatus(requireUnlock ? RESUME_STATUS.UNLOCKING : null);

          // Sem desbloqueio (sessão ativa), a renovação não mostra nada.
          const result = await attemptSessionResume({
            requireUnlock,
            onRenewalStart: requireUnlock
              ? () => setResumeStatus(RESUME_STATUS.RENEWING)
              : undefined,
          });

          if (isStale()) return discardStaleResume();

          // A renovação de uma sessão restrita continua restrita (RN-AUTH-38).
          if (
            result.outcome === RESUME_OUTCOMES.RESUMED &&
            result.session?.passwordChangeRequired
          ) {
            // HTTP 401 durante a troca: a senha temporária ainda está em
            // memória, então a troca segue com o token renovado.
            if (sessionRef.current && temporaryPasswordRef.current) {
              applySession(result.session);
              setResumeStatus(null);
              return true;
            }

            // Sem a senha temporária, a troca não pode ser feita: a sessão
            // restrita é apagada do aparelho e revogada, e o caminho é entrar
            // de novo (FEAT-AUTH-009).
            await clearSession().catch(() => {});
            await clearAllDrafts();
            revokeServerSession({
              accessToken: result.session.accessToken,
              refreshToken: result.session.refreshToken,
            });
            endSession({ openLogin: true });
            setResumeStatus(null);
            return false;
          }

          if (result.outcome === RESUME_OUTCOMES.RESUMED) {
            // Na abertura, o autocadastro pendente volta a ser consultado
            // (FEAT-USER-013). Com a sessão já em uso, a etapa não muda.
            if (!sessionRef.current) {
              const nextStage = await resolveAccessStage(result.session);
              if (isStale()) return discardStaleResume();
              applyAccessStage(nextStage);
            }
            applySession(result.session);
            setIsAuthenticated(true);
            setLoginNotice(null);
            setResumeStatus(null);
            return true;
          }

          if (result.outcome === RESUME_OUTCOMES.OFFLINE) {
            // "Tentar novamente" recomeça pelo desbloqueio.
            setResumeStatus(RESUME_STATUS.OFFLINE);
            await waitForUserAction();
            if (isStale()) return discardStaleResume();
            requireUnlock = true;
            continue;
          }

          if (result.outcome === RESUME_OUTCOMES.CONNECTION_LOST) {
            setResumeStatus(RESUME_STATUS.CONNECTION_LOST);
            await waitForUserAction();
            if (isStale()) return discardStaleResume();
          }

          // Renovação recusada pelo servidor: a sessão terminou, e os
          // rascunhos saem com ela (SPEC-014, D5). Falha de rede não apaga.
          if (result.sessionEnded) await clearAllDrafts();
          endSession({ openLogin: true });
          setResumeStatus(null);
          return false;
        }
      }

      const resumePromise = run().finally(() => {
        // Depois de um logout, outra retomada pode já ter começado.
        if (resumeInProgressRef.current === resumePromise) {
          resumeInProgressRef.current = null;
        }
      });
      resumeInProgressRef.current = resumePromise;
      return resumePromise;
    },
    [applyAccessStage, applySession, endSession],
  );

  const handleResumeAction = useCallback(() => {
    const resolve = pendingResumeActionRef.current;
    pendingResumeActionRef.current = null;
    resolve?.();
  }, []);

  // Abertura: limpa restos de instalação anterior e procura sessão guardada.
  useEffect(() => {
    let isMounted = true;

    ensureFreshInstallState()
      // Rascunhos vencidos saem do aparelho na abertura (SPEC-014, D4).
      .then(() => sweepExpiredDrafts())
      .then(() => restoreSession())
      .then((storedSession) => {
        if (isMounted) setHasStoredSession(Boolean(storedSession));
      })
      // Sem confirmar a instalação, não retoma: exige login (critério 3).
      .catch(() => {
        if (isMounted) setHasStoredSession(false);
      })
      .finally(() => {
        if (isMounted) setIsRestoringSession(false);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  // E também quando o app volta ao primeiro plano (SPEC-014, D4).
  useEffect(() => {
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") sweepExpiredDrafts();
    });
    return () => subscription?.remove?.();
  }, []);

  useEffect(() => {
    if (isRestoringSession || !hasStoredSession || !isReadyToResume) return;
    if (hasStartedOpeningResumeRef.current) return;

    hasStartedOpeningResumeRef.current = true;
    resumeAccess({ requireUnlock: true }).then((resumed) => {
      if (resumed) router.replace(entryRouteFor(accessStageRef.current));
    });
  }, [hasStoredSession, isReadyToResume, isRestoringSession, resumeAccess]);

  // HTTP 401: renova direto se a sessão está ativa; senão, pede desbloqueio.
  useEffect(
    () =>
      setAuthenticationRecoveryHandler(() =>
        resumeAccess({
          requireUnlock: !isLocalSessionActive(sessionRef.current),
        }),
      ),
    [resumeAccess],
  );

  // Devolve `{ accessStage }`: quem chama abre a rota da etapa
  // (`entryRouteFor`).
  const signIn = useCallback(
    async (credentials) => {
      const nextSession = await requestLogin(credentials);
      await saveSession(nextSession);
      // Troca de usuário: os rascunhos de quem usou o aparelho antes saem
      // (SPEC-014, D5).
      await clearDraftsExceptUser(nextSession.user?.id);
      const nextStage = await resolveAccessStage(nextSession);
      markSessionStarted();
      temporaryPasswordRef.current =
        nextStage === ACCESS_STAGE.PASSWORD_CHANGE ? credentials.password : null;
      applySession(nextSession);
      applyAccessStage(nextStage);
      setIsAuthenticated(true);
      setLoginNotice(null);
      return { accessStage: nextStage };
    },
    [applyAccessStage, applySession],
  );

  /**
   * Troca obrigatória do primeiro acesso: envia a senha temporária do login
   * como senha atual. A sessão deixa de ser restrita, e a etapa seguinte
   * (autocadastro ou acesso liberado) é devolvida em `{ accessStage }`.
   */
  const changeTemporaryPassword = useCallback(
    async (newPassword) => {
      const currentSession = sessionRef.current;

      await requestPasswordChange({
        accessToken: currentSession?.accessToken,
        currentPassword: temporaryPasswordRef.current,
        newPassword,
      });

      temporaryPasswordRef.current = null;
      const { passwordChangeRequired: _restricted, ...nextSession } = currentSession;
      await saveSession(nextSession).catch(() => {});
      const nextStage = await resolveAccessStage(nextSession);
      applySession(nextSession);
      applyAccessStage(nextStage);
      return { accessStage: nextStage };
    },
    [applyAccessStage, applySession],
  );

  // Autocadastro concluído (FEAT-USER-013): libera o restante do app.
  const finishRegistration = useCallback(() => {
    applyAccessStage(ACCESS_STAGE.READY);
  }, [applyAccessStage]);

  // Descarta a retomada em andamento, para que ela não autentique o usuário de
  // novo, e libera a que estiver esperando uma ação na tela.
  const cancelResume = useCallback(() => {
    sessionGenerationRef.current += 1;
    resumeInProgressRef.current = null;
    setResumeStatus(null);
    handleResumeAction();
  }, [handleResumeAction]);

  // Logout mantém o identificador de dispositivo. Apaga a sessão do aparelho
  // primeiro e encerra a do servidor em segundo plano, sem prender a tela.
  const signOut = useCallback(async () => {
    cancelResume();
    const currentSession = sessionRef.current;
    // O aparelho para de receber push antes de o token sair; a falha não
    // prende o logout (SPEC-040, D9).
    if (isPushDeviceRegistered()) {
      await unregisterPushDevice({ context: { userId: currentSession?.user?.id } });
    }
    await clearSession();
    await clearAllDrafts();
    // A marca de aviso de foto recusada visto sai com a conta (SPEC-017, US6).
    await clearRejectedPhotoNotices();
    endSession();
    revokeServerSession({
      accessToken: currentSession?.accessToken,
      refreshToken: currentSession?.refreshToken,
    });
  }, [cancelResume, endSession]);

  // HTTP 401 também na chamada repetida após a renovação: os tokens não
  // servem mais, e o app volta ao login sem mensagem técnica.
  useEffect(
    () =>
      setSessionEndedHandler(async () => {
        cancelResume();
        await clearSession().catch(() => {});
        await clearAllDrafts();
        endSession({ openLogin: true });
      }),
    [cancelResume, endSession],
  );

  const contextValue = useMemo(
    () => ({
      session,
      user: session?.user ?? null,
      isAuthenticated: isAuthenticated && Boolean(session?.accessToken),
      isRestoringSession,
      resumeStatus,
      loginNotice,
      accessStage,
      onResumeAction: handleResumeAction,
      signIn,
      signOut,
      changeTemporaryPassword,
      finishRegistration,
    }),
    [
      accessStage,
      changeTemporaryPassword,
      finishRegistration,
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
