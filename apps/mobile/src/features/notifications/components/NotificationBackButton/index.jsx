import { StyleSheet } from "react-native";
import BackButton from "@/components/ui/BackButton";
import { colors } from "@/theme";

/** "Voltar" das telas de notificações (NOTIF 40.03 e 40.10): roxo, só neste módulo. */
export default function NotificationBackButton(props) {
  return <BackButton {...props} color={colors.brand.eyebrow} style={styles.button} variant="frame" />;
}

const styles = StyleSheet.create({
  // No frame, a linha tem 20 de altura. A margem negativa mantém os 48 de toque sem
  // afastar o que vem abaixo.
  button: { gap: 6, marginVertical: -14 },
});
