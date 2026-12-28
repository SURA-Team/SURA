import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppState } from "react-native";
import useNotifications from "@/features/notifications/useNotifications";
import { subscribeNotificationsReceived } from "@/services/notifications/notification-handler";
import { NOTIFICATION_MODULES } from "@/services/notifications/notification-types";
import { listUnreadNotificationItems } from "@/services/notifications/notifications-service";

// Novidades de Tarefas (SPEC-037, D13): o contador da entrada de Minhas tarefas e
// a marca de novo dos itens. Tudo vem do Serviço de Notificações: o contador é o
// `unreadItemCount` do módulo `tasks` no resumo, e a marca, os itens de
// `listUnreadNotificationItems`. Ao abrir o detalhe, `useOpenNotificationItem`
// marca os avisos da tarefa como lidos, em todos os aparelhos. O app não guarda
// outro estado de lido (FR-012 da SPEC-040).

export const TASKS_MODULE = NOTIFICATION_MODULES.TASKS;

const EMPTY_IDS = Object.freeze(new Set());

/** Tarefas com aviso não lido, do resumo da central (`ModuleUnreadCount`). */
export function tasksNewsCountOf(modules) {
  const entry = (modules ?? []).find((item) => item?.module === TASKS_MODULE);
  const count = entry?.unreadItemCount;
  return Number.isFinite(count) && count > 0 ? count : 0;
}

/**
 * O contador da entrada de Minhas tarefas no menu (TAR 37.07 e 37.08). Com
 * `isVisible`, pede o resumo de novo: a divisão por módulo não vem na resposta
 * de marcar como lido, e o menu mostra o número de agora.
 */
export function useTasksNewsCount({ isVisible = false } = {}) {
  const { modules, refreshSummary } = useNotifications();

  useEffect(() => {
    if (isVisible) refreshSummary?.();
  }, [isVisible, refreshSummary]);

  return tasksNewsCountOf(modules);
}

/**
 * A marca de novo de Minhas tarefas (TAR 37.09). Os itens são lidos de novo quando
 * a tela ganha o foco (também na volta do detalhe), quando o "lido" do detalhe termina
 * depois dessa volta, quando o aplicativo volta ao primeiro plano com ela aberta, quando
 * chega um push e quando a conexão volta. Uma falha mantém as marcas que a tela já tinha.
 *
 * @param {{ enabled?: boolean }} [options] `false` sem a permissão de ver tarefas.
 * @returns {{ count: number, isNew: (taskId: string) => boolean, reload: () => Promise<void> }}
 */
export default function useTasksNews({ enabled = true } = {}) {
  const { isEnabled, modules, serviceContext, refreshOnMainScreen, connectionVersion, readVersion } =
    useNotifications();
  const [itemIds, setItemIds] = useState(EMPTY_IDS);
  const isActive = Boolean(isEnabled && enabled);
  // Só vale a resposta do último pedido.
  const requestRef = useRef(0);
  const isFocusedRef = useRef(false);
  const contextRef = useRef(serviceContext);
  useEffect(() => {
    contextRef.current = serviceContext;
  }, [serviceContext]);

  const reload = useCallback(async () => {
    if (!isActive) return;
    requestRef.current += 1;
    const request = requestRef.current;
    try {
      const result = await listUnreadNotificationItems(TASKS_MODULE, contextRef.current);
      if (request !== requestRef.current) return;
      setItemIds(new Set((result?.itemIds ?? []).map(String)));
    } catch {
      // A próxima ocasião tenta de novo.
    }
  }, [isActive]);

  useFocusEffect(
    useCallback(() => {
      if (!isActive) return undefined;
      isFocusedRef.current = true;
      // Tela principal de Tarefas: o resumo, no máximo uma vez a cada 30 s (D13 da
      // SPEC-040). O menu pede o resumo de novo quando abre.
      refreshOnMainScreen?.();
      reload();
      // O aviso pode ter sido lido em outro aparelho (cenário 3.4). O resumo, quem pede
      // na volta é o provedor.
      const subscription = AppState.addEventListener("change", (state) => {
        if (state === "active") reload();
      });
      return () => {
        isFocusedRef.current = false;
        subscription?.remove?.();
      };
    }, [isActive, refreshOnMainScreen, reload]),
  );

  useEffect(() => {
    if (!isActive) return undefined;
    return subscribeNotificationsReceived((data) => {
      if (!data?.module || data.module === TASKS_MODULE) reload();
    });
  }, [isActive, reload]);

  useEffect(() => {
    if (isActive && connectionVersion > 0) reload();
  }, [connectionVersion, isActive, reload]);

  // O detalhe envia o "lido" também ao sair, junto com a leitura do foco: se ela
  // responder antes, a marca voltaria. Com outra tela na frente, o foco lê depois. Só
  // um "lido" novo conta: o que já tinha acontecido quando a tela abriu, o foco já leu.
  const seenReadVersionRef = useRef(readVersion);
  useEffect(() => {
    if (seenReadVersionRef.current === readVersion) return;
    seenReadVersionRef.current = readVersion;
    if (!isActive || !isFocusedRef.current) return;
    reload();
  }, [isActive, readVersion, reload]);

  const isNew = useCallback(
    (taskId) => isActive && taskId != null && itemIds.has(String(taskId)),
    [isActive, itemIds],
  );

  return { count: isActive ? tasksNewsCountOf(modules) : 0, isNew, reload };
}
