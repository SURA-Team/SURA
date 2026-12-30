import { router, usePathname } from "expo-router";
import { useEffect } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  bellAccessibilityLabel,
  formatBellCount,
} from "@/features/notifications/notification-list-model";
import useNotifications from "@/features/notifications/useNotifications";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import { colors, fontVariants } from "@/theme";

/**
 * Sino do cabeçalho (NOTIF 40.01 com não lidos e 40.02 sem), à esquerda do
 * menu, com o contador de não lidos da central e "99+" acima de 99. O leitor de
 * tela lê o total exato. O toque abre a central.
 *
 * Cada tela principal que mostra o cabeçalho pede o resumo de novo, no máximo a
 * cada 30 segundos (D13).
 */
export default function NotificationBell() {
  const pathname = usePathname();
  const { unreadCount, refreshOnMainScreen } = useNotifications();
  const countText = formatBellCount(unreadCount);

  useEffect(() => {
    refreshOnMainScreen?.();
  }, [pathname, refreshOnMainScreen]);

  function openCenter() {
    if (pathname === NOTIFICATION_ROUTES.CENTER) return;
    router.push(NOTIFICATION_ROUTES.CENTER);
  }

  return (
    <Pressable
      accessibilityHint="Abre a central de notificações"
      accessibilityLabel={bellAccessibilityLabel(unreadCount)}
      accessibilityRole="button"
      hitSlop={8}
      onPress={openCenter}
      style={({ pressed }) => [styles.button, pressed && styles.pressed]}
      testID="notification-bell"
    >
      <Icon color={colors.text.onBrand} name="bell" size={20} />
      {countText ? (
        <View accessible={false} style={styles.counter} testID="notification-bell-counter">
          <Text style={styles.counterText}>{countText}</Text>
        </View>
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  // Mesmo tamanho do botão do menu ao lado.
  button: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.whiteSoft,
  },
  pressed: {
    opacity: 0.72,
    transform: [{ scale: 0.98 }],
  },
  // "Contador" do `Chat / Navbar Top` (40.01): vermelho, borda da cor do
  // cabeçalho, sobre o canto do sino. No frame, ele fica a 4 do topo e a 24 da
  // esquerda, com a borda por fora; aqui a borda conta na posição.
  counter: {
    position: "absolute",
    top: 2,
    left: 22,
    minWidth: 18,
    paddingHorizontal: 5,
    paddingVertical: 1,
    borderRadius: 10,
    borderWidth: 2,
    borderColor: colors.palette.primary[900],
    alignItems: "center",
    backgroundColor: colors.wireframe.errorStrong,
  },
  counterText: {
    ...fontVariants.inter.bold,
    fontSize: 11,
    lineHeight: 13,
    color: colors.text.onBrand,
  },
});
