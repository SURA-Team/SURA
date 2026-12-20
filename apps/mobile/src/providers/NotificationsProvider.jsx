import * as Network from "expo-network";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AppState } from "react-native";
import useAuth from "../hooks/useAuth";
import { ACCESS_STAGE } from "../services/auth/access-stage";
import {
  installNotificationHandler,
  subscribeNotificationsReceived,
} from "../services/notifications/notification-handler";
import { rememberSessionUser } from "../services/notifications/notification-response";
import {
  getNotificationUnreadSummary,
  markAllNotificationsAsRead,
  markNotificationsAsRead,
} from "../services/notifications/notifications-service";
import {
  PUSH_PERMISSION,
  subscribePushTokenChanges,
  syncPushRegistration,
} from "../services/notifications/push-registration";
import { NotificationsContext } from "./notifications-context";

// Estado das notificações no aplicativo (SPEC-040, D9, D12, D13 e D14): o
// resumo de não lidos do sino, a última lista da central (para o NOTIF 40.06),
// a permissão do celular (para o 40.11) e o registro do aparelho para push.
//
// O resumo é pedido ao entrar, ao voltar ao primeiro plano, ao reconectar,
// quando chega um push com o aplicativo aberto e quando a pessoa abre a tela
// principal de um módulo, no máximo uma vez a cada 30 segundos. Nunca por
// temporizador: toda requisição autenticada renova a inatividade da sessão
// (ADR-005). Depois de marcar como lido, o contador vem da própria resposta.
//
// Nada é gravado no aparelho; tudo zera no logout (`data-model.md`, "Aplicativo").

export const MAIN_SCREEN_REFRESH_INTERVAL_MS = 30 * 1000;

export { NotificationsContext };

const EMPTY_SUMMARY = Object.freeze({ unreadCount: 0, modules: [] });

function normalizeSummary(summary) {
  return {
    unreadCount: Number.isFinite(summary?.unreadCount) ? summary.unreadCount : 0,
    modules: Array.isArray(summary?.modules) ? summary.modules : [],
  };
}

export default function NotificationsProvider({ children }) {
  const { accessStage, isAuthenticated, user } = useAuth();
  const userId = user?.id ?? null;
  const email = user?.email;
  const rolesKey = (user?.roles ?? []).join(",");
  const isEnabled = Boolean(isAuthenticated && accessStage === ACCESS_STAGE.READY && userId);

  const serviceContext = useMemo(
    () => ({ userId, email, roles: rolesKey ? rolesKey.split(",") : [] }),
    [email, rolesKey, userId],
  );
  const contextRef = useRef(serviceContext);
  useEffect(() => {
    contextRef.current = serviceContext;
  }, [serviceContext]);

  const [summary, setSummary] = useState(EMPTY_SUMMARY);
  const [cachedList, setCachedList] = useState(null);
  const [permission, setPermission] = useState(PUSH_PERMISSION.UNSUPPORTED);
  const [connectionVersion, setConnectionVersion] = useState(0);
  // Soma 1 a cada "lido" aceito: quem mostra marcas por item lê de novo.
  const [readVersion, setReadVersion] = useState(0);
  const lastRefreshRef = useRef(0);
  // Muda a cada sessão: a resposta pedida antes do logout é descartada.
  const sessionRef = useRef(0);

  // O logout, ou a troca de pessoa, zera tudo na mesma renderização.
  const sessionKey = isEnabled ? userId : null;
  const [currentSessionKey, setCurrentSessionKey] = useState(sessionKey);
  if (currentSessionKey !== sessionKey) {
    setCurrentSessionKey(sessionKey);
    setSummary(EMPTY_SUMMARY);
    setCachedList(null);
    setPermission(PUSH_PERMISSION.UNSUPPORTED);
  }
  useEffect(() => {
    sessionRef.current += 1;
    lastRefreshRef.current = 0;
  }, [sessionKey]);

  const refreshSummary = useCallback(
    async ({ minIntervalMs = 0 } = {}) => {
      if (!isEnabled) return null;
      const now = Date.now();
      if (minIntervalMs && now - lastRefreshRef.current < minIntervalMs) return null;
      lastRefreshRef.current = now;

      const session = sessionRef.current;
      try {
        const next = normalizeSummary(await getNotificationUnreadSummary(serviceContext));
        if (session === sessionRef.current) setSummary(next);
        return next;
      } catch {
        // O sino fica com o último valor; a próxima ocasião tenta de novo.
        return null;
      }
    },
    [isEnabled, serviceContext],
  );

  const refreshOnMainScreen = useCallback(
    () => refreshSummary({ minIntervalMs: MAIN_SCREEN_REFRESH_INTERVAL_MS }),
    [refreshSummary],
  );

  // O contador da resposta já é o atualizado; a divisão por módulo vem na
  // próxima consulta do resumo.
  const applyUnreadCount = useCallback((result, session) => {
    if (session !== sessionRef.current) return;
    setReadVersion((version) => version + 1);
    if (!Number.isFinite(result?.unreadCount)) return;
    setSummary((current) => ({ ...current, unreadCount: result.unreadCount }));
  }, []);

  const markRead = useCallback(
    async (input) => {
      if (!isEnabled) return null;
      const session = sessionRef.current;
      const result = await markNotificationsAsRead(input, serviceContext);
      applyUnreadCount(result, session);
      return result;
    },
    [applyUnreadCount, isEnabled, serviceContext],
  );

  const markNotificationsRead = useCallback(
    (notificationIds) =>
      notificationIds?.length ? markRead({ notificationIds }) : Promise.resolve(null),
    [markRead],
  );

  const markItemsRead = useCallback(
    (module, itemIds) =>
      module && itemIds?.length ? markRead({ items: { module, itemIds } }) : Promise.resolve(null),
    [markRead],
  );

  const markAllRead = useCallback(async () => {
    if (!isEnabled) return null;
    const session = sessionRef.current;
    const result = await markAllNotificationsAsRead(serviceContext);
    applyUnreadCount(result, session);
    return result;
  }, [applyUnreadCount, isEnabled, serviceContext]);

  // Entrada: resumo, pessoa da sessão e registro do aparelho, com o pedido da
  // permissão na primeira vez (D9 e D14).
  useEffect(() => {
    if (!isEnabled) return undefined;
    let active = true;
    rememberSessionUser(userId);
    Promise.resolve().then(() => refreshSummary());
    syncPushRegistration({ requestPermission: true, context: serviceContext }).then((state) => {
      if (active) setPermission(state);
    });
    return () => {
      active = false;
    };
    // Uma vez por sessão; as mudanças do contexto não pedem outra permissão.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isEnabled, userId]);

  // Volta ao primeiro plano: resumo, permissão lida de novo e registro renovado.
  useEffect(() => {
    if (!isEnabled) return undefined;
    let active = true;
    const subscription = AppState.addEventListener("change", (state) => {
      if (state !== "active") return;
      refreshSummary();
      syncPushRegistration({ context: contextRef.current }).then((next) => {
        if (active) setPermission(next);
      });
    });
    return () => {
      active = false;
      subscription?.remove?.();
    };
  }, [isEnabled, refreshSummary]);

  // Reconexão: resumo e aviso às telas, que atualizam a lista (cenário 2.7).
  useEffect(() => {
    if (!isEnabled) return undefined;
    let wasConnected = null;
    let subscription = null;
    try {
      subscription = Network.addNetworkStateListener((state) => {
        const isConnected = state?.isConnected !== false && state?.isInternetReachable !== false;
        if (wasConnected === false && isConnected) {
          refreshSummary();
          setConnectionVersion((version) => version + 1);
        }
        wasConnected = isConnected;
      });
    } catch {
      subscription = null;
    }
    return () => subscription?.remove?.();
  }, [isEnabled, refreshSummary]);

  // Push com o aplicativo aberto: o do item aberto fica lido; todos atualizam
  // o sino (D12 e D13).
  useEffect(() => {
    if (!isEnabled) return undefined;
    const removeHandler = installNotificationHandler({
      onOpenItemPush: (data) => {
        const input = data?.notificationId
          ? { notificationIds: [String(data.notificationId)] }
          : { items: { module: data.module, itemIds: [String(data.itemId)] } };
        markRead(input).catch(() => {});
      },
    });
    const stopListening = subscribeNotificationsReceived(() => {
      refreshSummary();
    });
    return () => {
      removeHandler();
      stopListening();
    };
  }, [isEnabled, markRead, refreshSummary]);

  // Token novo do sistema (D9).
  useEffect(() => {
    if (!isEnabled) return undefined;
    return subscribePushTokenChanges(() => contextRef.current);
  }, [isEnabled]);

  const value = useMemo(
    () => ({
      isEnabled,
      unreadCount: isEnabled ? summary.unreadCount : 0,
      modules: isEnabled ? summary.modules : [],
      permission: isEnabled ? permission : PUSH_PERMISSION.UNSUPPORTED,
      connectionVersion,
      readVersion,
      cachedList: isEnabled ? cachedList : null,
      serviceContext,
      setCachedList,
      refreshSummary,
      refreshOnMainScreen,
      markNotificationsRead,
      markItemsRead,
      markAllRead,
    }),
    [
      cachedList,
      connectionVersion,
      isEnabled,
      markAllRead,
      markItemsRead,
      markNotificationsRead,
      permission,
      readVersion,
      refreshOnMainScreen,
      refreshSummary,
      serviceContext,
      summary,
    ],
  );

  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>;
}
