import { Linking, Platform, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import useNotifications from "@/features/notifications/useNotifications";
import { NOTIFICATION_PERMISSION } from "@/providers/notifications-context";
import { colors, fontVariants } from "@/theme";

export const NOTIFICATIONS_OFF_TEXTS = Object.freeze({
  title: "As notificações do S.U.R.A. estão desligadas",
  description:
    "Você não vai saber quando chegar um aviso de conversa, tarefa, arquivo ou convite. Para ligar: Ajustes do celular › S.U.R.A. › Notificações › Permitir.",
  action: "Abrir ajustes do celular",
});

/**
 * Aviso de notificações desligadas no celular (NOTIF 40.11, o CHAT 28.08; D14).
 * Aparece só com a permissão negada, e some quando ela volta, conferida a cada
 * volta ao primeiro plano. Na web não há push nem este aviso. O botão abre os
 * ajustes do aplicativo no celular.
 */
export default function NotificationsOffNotice({ style }) {
  const { permission } = useNotifications();
  if (Platform.OS === "web" || permission !== NOTIFICATION_PERMISSION.DENIED) return null;

  return (
    <View accessibilityRole="alert" style={[styles.card, style]} testID="notifications-off-notice">
      <View style={styles.row}>
        <Icon color={colors.palette.yellow[900]} name="bell-off" size={20} />
        <Text accessibilityRole="header" style={styles.title}>
          {NOTIFICATIONS_OFF_TEXTS.title}
        </Text>
      </View>
      <Text style={styles.description}>{NOTIFICATIONS_OFF_TEXTS.description}</Text>
      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        label={NOTIFICATIONS_OFF_TEXTS.action}
        onPress={() => {
          Linking.openSettings().catch(() => {});
        }}
        size={BUTTON_SIZES.LARGE}
        style={styles.button}
        textStyle={styles.buttonText}
      />
    </View>
  );
}

// Valores do "Aviso — notificações desligadas" do 40.11.
const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 10,
    borderRadius: 16,
    backgroundColor: colors.palette.yellow[50],
  },
  row: { flexDirection: "row", alignItems: "center", gap: 10 },
  title: {
    ...fontVariants.inter.bold,
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.yellow[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.yellow[900],
  },
  button: {
    alignSelf: "stretch",
    height: 48,
    borderRadius: 12,
    borderWidth: 1.5,
    borderColor: colors.palette.yellow[900],
    backgroundColor: "transparent",
  },
  buttonText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.palette.yellow[900],
  },
});
