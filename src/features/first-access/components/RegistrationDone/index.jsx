import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import { colors, fontVariants, typography } from "@/theme";

/** "Conta criada!" (USR 03.17): só depois da resposta de sucesso. */
export default function RegistrationDone({ onGoHome }) {
  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <AuthScreenHeader
        description="Seu acesso foi liberado."
        eyebrow="Tudo pronto"
        title="Conta criada!"
      />
      <View style={styles.iconCircle}>
        <Icon color={colors.status.successText} name="check" size={28} />
      </View>
      <Text style={styles.text}>
        Você já está conectado. Se enviou uma foto de perfil, ela passa por uma verificação rápida.
      </Text>
      <Button label="Ir para o início" onPress={onGoHome} size={BUTTON_SIZES.LARGE} style={styles.button} />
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
  text: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  button: { marginTop: 24, borderRadius: 14 },
});
