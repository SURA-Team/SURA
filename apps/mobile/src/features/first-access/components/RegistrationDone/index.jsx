import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import { colors, fontVariants } from "@/theme";

/**
 * "Conta criada!" (USR 17.20): só depois da resposta de sucesso. "Ir para o
 * início" fica na barra fixa da tela.
 */
export default function RegistrationDone() {
  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      <View style={styles.iconCircle}>
        <Icon color={colors.frames.successIcon} name="check-circle" size={32} />
      </View>
      <AuthScreenHeader
        description="Sua conta está pronta e você já entrou."
        eyebrow="Tudo pronto"
        title="Conta criada!"
      />
      <View style={styles.note} testID="registration-done-note">
        <Icon color={colors.text.violetStrong} name="info" size={20} />
        <Text style={styles.noteText}>
          Se você enviou uma foto de perfil, ela passa por uma verificação rápida.
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  note: {
    // O texto de apoio já deixa 20 embaixo.
    marginTop: -20,
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: colors.border.violet,
    borderRadius: 16,
    backgroundColor: colors.surface.tintSoft,
  },
  noteText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.violetStrong,
  },
  // À esquerda, como no frame.
  iconCircle: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.frames.successSurface,
  },
});
