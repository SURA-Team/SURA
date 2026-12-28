import { StyleSheet, View } from "react-native";
import Icon from "@/components/ui/Icon";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import RegistrationAlert, { ALERT_TONES } from "@/features/first-access/components/RegistrationAlert";
import { colors } from "@/theme";

/**
 * "Conta criada!" (USR 17.20): só depois da resposta de sucesso. "Ir para o
 * início" fica na barra fixa da tela.
 */
export default function RegistrationDone() {
  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <View style={styles.iconCircle}>
        <Icon color={colors.status.successText} name="check-circle" size={32} />
      </View>
      <AuthScreenHeader
        description="Sua conta está pronta e você já entrou."
        eyebrow="Tudo pronto"
        title="Conta criada!"
      />
      <RegistrationAlert
        style={styles.note}
        title="Se você enviou uma foto de perfil, ela passa por uma verificação rápida."
        tone={ALERT_TONES.INFO}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  // O texto de apoio já deixa 20 embaixo.
  note: { marginTop: -20 },
  // À esquerda, como no frame.
  iconCircle: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.status.successBackground,
  },
});
