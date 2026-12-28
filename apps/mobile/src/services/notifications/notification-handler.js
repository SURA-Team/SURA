import { getNotificationsModule } from "./notifications-native";

// Push com o aplicativo em primeiro plano (SPEC-040, D12). O servidor não sabe
// qual tela está aberta e envia o push. O aplicativo decide: se o item do push
// é o da tela aberta, não mostra nada, e quem instalou o tratador marca o aviso
// como lido; se não é, mostra. As telas de item informam o que está aberto por
// `registerOpenNotificationItems`, pelo gancho `useOpenNotificationItem`.

/** O push aparece como no aplicativo fechado. */
export const SHOWN_BEHAVIOR = Object.freeze({
  shouldShowBanner: true,
  shouldShowList: true,
  shouldPlaySound: true,
  shouldSetBadge: false,
});

/** O push do item aberto não aparece. */
export const HIDDEN_BEHAVIOR = Object.freeze({
  shouldShowBanner: false,
  shouldShowList: false,
  shouldPlaySound: false,
  shouldSetBadge: false,
});

let nextToken = 0;
const openItems = new Map();
const inAppPresenters = new Map();

/**
 * Informa que a tela atual mostra estes itens. Devolve a função que desfaz o
 * registro, chamada quando a tela sai.
 */
export function registerOpenNotificationItems(module, itemIds) {
  nextToken += 1;
  const token = nextToken;
  openItems.set(token, { module, itemIds: new Set((itemIds ?? []).map(String)) });
  return () => {
    openItems.delete(token);
  };
}

/** Só para os testes. */
export function resetOpenNotificationItems() {
  openItems.clear();
  inAppPresenters.clear();
}

/**
 * Informa que o aplicativo mostra, ele mesmo, os pushes aceitos por
 * `accepts(notification)`, como o aviso no topo do Chat (SPEC-028, D9): esses
 * não aparecem como aviso do sistema. Devolve a função que desfaz o registro.
 */
export function registerInAppPushPresenter(accepts) {
  nextToken += 1;
  const token = nextToken;
  inAppPresenters.set(token, accepts);
  return () => {
    inAppPresenters.delete(token);
  };
}

/** Se algum aviso do aplicativo mostra este push. */
export function isPushShownInApp(notification) {
  for (const accepts of inAppPresenters.values()) {
    try {
      if (accepts(notification)) return true;
    } catch {
      // Um aviso com defeito não esconde o push.
    }
  }
  return false;
}

/** Os dados do push, como o servidor os manda (`data-model.md`, "Conteúdo do push"). */
export function pushDataOf(notification) {
  const data = notification?.request?.content?.data;
  return data && typeof data === "object" ? data : {};
}

/** Se o push é de um item que está aberto. O push agrupado sem `itemId` não é. */
export function isPushForOpenItem(data) {
  const module = data?.module;
  const itemId = data?.itemId === undefined || data?.itemId === null ? "" : String(data.itemId);
  if (!module || !itemId) return false;
  for (const entry of openItems.values()) {
    if (entry.module === module && entry.itemIds.has(itemId)) return true;
  }
  return false;
}

/**
 * Tratador do `setNotificationHandler`. `onOpenItemPush(data)` é chamado com o
 * push escondido, para marcar o aviso como lido.
 */
export function createNotificationHandler({ onOpenItemPush } = {}) {
  return {
    handleNotification: async (notification) => {
      const data = pushDataOf(notification);
      if (isPushForOpenItem(data)) {
        try {
          onOpenItemPush?.(data);
        } catch {
          // Marcar como lido não pode impedir a resposta ao sistema.
        }
        return HIDDEN_BEHAVIOR;
      }
      // O aviso do aplicativo aparece no lugar do aviso do sistema.
      if (isPushShownInApp(notification)) return HIDDEN_BEHAVIOR;
      return SHOWN_BEHAVIOR;
    },
  };
}

/** Instala o tratador; devolve a função que o retira. Nada na web. */
export function installNotificationHandler(options) {
  const Notifications = getNotificationsModule();
  if (!Notifications) return () => {};

  Notifications.setNotificationHandler(createNotificationHandler(options));
  return () => Notifications.setNotificationHandler(null);
}

/** Ouve os pushes que chegam com o aplicativo aberto (D13). */
export function subscribeNotificationsReceived(listener) {
  const Notifications = getNotificationsModule();
  if (!Notifications) return () => {};

  const subscription = Notifications.addNotificationReceivedListener((notification) =>
    listener(pushDataOf(notification), notification),
  );
  return () => subscription?.remove?.();
}
