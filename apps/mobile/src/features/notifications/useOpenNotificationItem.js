import { useEffect, useRef } from "react";
import useNotifications from "@/features/notifications/useNotifications";
import {
  registerOpenNotificationItems,
  subscribeNotificationsReceived,
} from "@/services/notifications/notification-handler";

/**
 * Gancho das telas de item (SPEC-040, D11 e D12). Enquanto a tela mostra estes
 * itens do módulo:
 *
 * - os avisos deles ficam lidos ao abrir a tela, quando chega um push deles e
 *   quando a tela sai, para valer também o resultado que aparece na tela antes
 *   de o aviso existir na central (cenários 2.5 e 4.4);
 * - o push deles, com o aplicativo aberto, não aparece.
 *
 * O lido mora só na central: o módulo não guarda outro (FR-012).
 *
 * @param {string} module `NotificationModule`, como `files` ou `tasks`.
 * @param {string[]} itemIds itens mostrados; vazio não marca nada.
 */
export default function useOpenNotificationItem(module, itemIds) {
  const { isEnabled, markItemsRead } = useNotifications();
  const ids = (itemIds ?? []).filter(Boolean).map(String);
  // Pelo conteúdo: a tela pode montar um array novo a cada renderização.
  const idsKey = ids.join("\n");
  const markRef = useRef(markItemsRead);
  useEffect(() => {
    markRef.current = markItemsRead;
  }, [markItemsRead]);

  useEffect(() => {
    if (!isEnabled || !module || !idsKey) return undefined;
    const currentIds = idsKey.split("\n");
    const mark = () => {
      markRef.current?.(module, currentIds)?.catch?.(() => {});
    };

    const release = registerOpenNotificationItems(module, currentIds);
    mark();
    const stopListening = subscribeNotificationsReceived((data) => {
      if (data?.module === module && currentIds.includes(String(data?.itemId))) mark();
    });

    return () => {
      release();
      stopListening();
      mark();
    };
  }, [idsKey, isEnabled, module]);
}
