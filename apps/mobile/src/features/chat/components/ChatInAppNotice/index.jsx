import { router } from "expo-router";
import { useCallback, useContext, useEffect, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  IN_APP_NOTICE_DURATION_MS,
  IN_APP_NOTICE_TEXT,
  inAppNoticeOf,
} from "@/features/chat/in-app-notice";
import useNotifications from "@/features/notifications/useNotifications";
import {
  registerInAppPushPresenter,
  subscribeNotificationsReceived,
} from "@/services/notifications/notification-handler";
import {
  notificationFromPushData,
  openNotification,
} from "@/services/notifications/notification-response";
import { colors, fontVariants } from "@/theme";

// Distância do topo: logo abaixo do cabeçalho do app (CHAT 28.02: cabeçalho de
// 132 e aviso 10 abaixo; o `AppHeader` tem 104 além da área segura).
const TOP_OFFSET = 104 + 10;

/**
 * Cartão do aviso (CHAT 28.02): o ícone do tipo da conversa (no lugar do avatar,
 * UX/UI 2026-12-19), o título do push, o texto fixo e o X.
 * Tocar no cartão abre a conversa; o X só fecha.
 */
export function ChatInAppNotice({ title, icon = "thread", onPress, onClose, top = TOP_OFFSET }) {
  return (
    <View pointerEvents="box-none" style={[styles.wrapper, { top }]}>
      <Pressable
        accessibilityHint="Abre a conversa"
        accessibilityLabel={title ? `${title}. ${IN_APP_NOTICE_TEXT}` : IN_APP_NOTICE_TEXT}
        accessibilityLiveRegion="polite"
        accessibilityRole="button"
        onPress={onPress}
        style={styles.card}
        testID="chat-in-app-notice"
      >
        <ConversationIcon presentation={{ icon, avatar: null }} size={40} />
        <View style={styles.column} testID="chat-in-app-notice-texts">
          {title ? (
            <Text numberOfLines={1} style={styles.title}>
              {title}
            </Text>
          ) : null}
          <Text numberOfLines={1} style={styles.text}>
            {IN_APP_NOTICE_TEXT}
          </Text>
        </View>
        <Pressable
          accessibilityLabel="Fechar aviso"
          accessibilityRole="button"
          onPress={onClose}
          style={styles.close}
        >
          <Icon color={colors.palette.grey[500]} name="x" size={20} />
        </Pressable>
      </Pressable>
    </View>
  );
}

/**
 * Mostra o aviso do CHAT 28.02 por cima da navegação (SPEC-028, D9). Só com a
 * sessão pronta e com push no aparelho: na web, ou sem a permissão, nenhum
 * push chega e nada aparece. Enquanto montado, o push do Chat que vira aviso
 * não aparece também como aviso do sistema.
 */
export default function ChatInAppNoticeHost() {
  const { isEnabled, serviceContext, markNotificationsRead } = useNotifications();
  const insets = useContext(SafeAreaInsetsContext);
  const [notice, setNotice] = useState(null);
  // Sem sessão, o aviso aberto é descartado na mesma renderização.
  const [wasEnabled, setWasEnabled] = useState(isEnabled);
  if (wasEnabled !== isEnabled) {
    setWasEnabled(isEnabled);
    if (!isEnabled) setNotice(null);
  }

  useEffect(() => {
    if (!isEnabled) return undefined;
    const release = registerInAppPushPresenter((notification) => Boolean(inAppNoticeOf(notification)));
    const stopListening = subscribeNotificationsReceived((_data, notification) => {
      const next = inAppNoticeOf(notification);
      if (next) setNotice(next);
    });
    return () => {
      release();
      stopListening();
    };
  }, [isEnabled]);

  useEffect(() => {
    if (!notice) return undefined;
    const timer = setTimeout(() => setNotice(null), IN_APP_NOTICE_DURATION_MS);
    return () => clearTimeout(timer);
  }, [notice]);

  const close = useCallback(() => setNotice(null), []);

  const open = useCallback(() => {
    if (!notice) return;
    setNotice(null);
    openNotification(notificationFromPushData(notice.data), {
      context: serviceContext,
      markAsRead: markNotificationsRead,
      navigate: (route) => router.push(route),
    }).catch(() => {});
  }, [markNotificationsRead, notice, serviceContext]);

  if (!isEnabled || !notice) return null;

  return (
    <ChatInAppNotice
      key={notice.key}
      onClose={close}
      onPress={open}
      icon={notice.icon}
      title={notice.title}
      top={(insets?.top ?? 0) + TOP_OFFSET}
    />
  );
}

const styles = StyleSheet.create({
  wrapper: {
    position: "absolute",
    left: 16,
    right: 16,
  },
  // CHAT 28.02: cartão branco com borda, cantos de 16, 14 nas laterais, 12 em
  // cima e embaixo, 12 entre as partes e sombra.
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.15,
    shadowRadius: 18,
    elevation: 6,
  },
  column: { flex: 1, minWidth: 0, gap: 2 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  text: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  // Área de toque de 44 em volta do X de 20.
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center", margin: -12 },
});
