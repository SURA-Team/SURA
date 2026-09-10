import { useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormField from "@/features/auth/components/FormField";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import { forgotPassword } from "@/services/auth/auth-service";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

export default function ForgotPasswordScreen({ onBackToLogin }) {
  const [destination, setDestination] = useState("");
  const [modalConfig, setModalConfig] = useState(null);
  const [isSending, setIsSending] = useState(false);
  const [destinationError, setDestinationError] = useState(null);

  function handleDestinationChange(value) {
    setDestination(value);
    if (destinationError) setDestinationError(null);
  }

  async function handleSendLink() {
    if (isSending) return;

    const email = destination.trim();

    if (!email) {
      setDestinationError("Digite seu e-mail.");
      setModalConfig({
        iconName: "error",
        title: "Informe seus dados",
        description: "Digite seu e-mail para continuar.",
        primaryAction: { label: "Fechar" },
      });
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setDestinationError("Digite um e-mail válido.");
      return;
    }

    Keyboard.dismiss();
    setIsSending(true);
    try {
      await forgotPassword({ email });
      setModalConfig({
        iconName: "confirmed",
        title: "Pedido recebido",
        description:
          "Se seus dados estiverem cadastrados, você receberá um link para criar uma nova senha.",
        primaryAction: { label: "Fechar" },
        secondaryAction: {
          label: "Reenviar link",
          closeOnPress: false,
          onPress: handleSendLink,
        },
      });
    } catch {
      setModalConfig({
        iconName: "error",
        title: "Não foi possível enviar",
        description:
          "Houve um problema ao enviar seu pedido. Tente novamente em alguns instantes.",
        primaryAction: { label: "Fechar" },
      });
    } finally {
      setIsSending(false);
    }
  }

  return (
    <View style={styles.container}>
      <AuthScreenHeader
        eyebrow="Recuperar acesso"
        title="Redefinir sua senha"
        description="Informe seu e-mail. Será enviado um link para você criar uma nova senha."
      />
      <FormField
        label="E-mail"
        placeholder="E-mail"
        value={destination}
        onChangeText={handleDestinationChange}
        error={destinationError}
        autoCapitalize="none"
      />
      <View style={styles.buttonGroup}>
        <Button
          label="Enviar link"
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.PRIMARY}
          onPress={handleSendLink}
        />
        <Button
          label="Voltar à tela de entrada"
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          onPress={onBackToLogin}
        />
      </View>
      <View style={styles.infoBox}>
        <Text style={styles.infoText}>
          Você receberá um link seguro para criar uma nova senha.
        </Text>
      </View>

      <AppModal
        visible={Boolean(modalConfig)}
        {...(modalConfig ?? {})}
        onRequestClose={() => setModalConfig(null)}
      />
      <LoadingOverlay
        accessibilityLabel="Enviando link"
        visible={isSending && !modalConfig}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  buttonGroup: {
    gap: spacing.smd,
    marginVertical: spacing.xl,
  },
  infoBox: {
    marginTop: 2,
    borderWidth: 1,
    borderColor: colors.border.violet,
    borderRadius: radii.r14,
    padding: 14,
    backgroundColor: colors.surface.tintSoft,
  },
  infoText: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.text.violetStrong,
  },
});
