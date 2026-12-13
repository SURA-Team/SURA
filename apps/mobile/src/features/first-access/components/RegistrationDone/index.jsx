import { StyleSheet, View } from "react-native";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import { colors } from "@/theme";

/**
 * "Conta criada!" (USR 17.20): só depois da resposta de sucesso. "Ir para o
 * início" fica na barra fixa da tela.
 */
export default function RegistrationDone() {
  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <View style={styles.iconCircle}>
        <Icon color={colors.status.successText} name="check" size={28} />
      </View>
      <AuthScreenHeader
        description="Sua conta está pronta e você já entrou."
        eyebrow="Tudo pronto"
        title="Conta criada!"
      />
      <InlineAlert
        title="Se você enviou uma foto de perfil, ela passa por uma verificação rápida."
        tone={ALERT_TONES.INFO}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 24 },
  iconCircle: {
    width: 64,
    height: 64,
    alignSelf: "center",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.status.successBackground,
  },
});
