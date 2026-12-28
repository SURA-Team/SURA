import { router } from "expo-router";
import { useCallback } from "react";
import { ScrollView, StyleSheet } from "react-native";
import NotificationBackButton from "@/features/notifications/components/NotificationBackButton";
import UnavailableItem from "@/features/notifications/components/UnavailableItem";
import useHardwareBack from "@/hooks/useHardwareBack";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import { colors } from "@/theme";

/**
 * Item que não está mais disponível (NOTIF 40.10; FR-008 e cenário 2.8). "Voltar"
 * e "Voltar para as notificações" levam à central.
 */
export default function UnavailableItemScreen() {
  const backToCenter = useCallback(() => {
    router.replace(NOTIFICATION_ROUTES.CENTER);
  }, []);

  useHardwareBack(
    useCallback(() => {
      backToCenter();
      return true;
    }, [backToCenter]),
  );

  return (
    <ScrollView contentContainerStyle={styles.content} style={styles.screen}>
      <NotificationBackButton accessibilityLabel="Voltar para as notificações" onPress={backToCenter} />
      <UnavailableItem onBackToCenter={backToCenter} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 24,
    gap: 16,
  },
});
