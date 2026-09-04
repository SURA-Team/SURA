import { useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import AppModal from "../AppModal";
import AuthScreenHeader from "../AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "../Button";
import FormField from "../FormField";
import LoadingOverlay from "../LoadingOverlay";
import { forgotPassword } from "../../services/auth/auth-service";

export default function ForgotPasswordScreen({ onBackToLogin }) {
  const [destination, setDestination] = useState("");
  const [modalConfig, setModalConfig] = useState(null);
  const [isSending, setIsSending] = useState(false);

  async function handleSendLink() {
    if (isSending) return;

    const email = destination.trim();

    if (!email) {
      setModalConfig({
        iconName: "error",
        title: "Informe seu e-mail",
        description: "Digite o e-mail cadastrado para receber o link.",
        primaryAction: { label: "Fechar" },
      });
      return;
    }

    Keyboard.dismiss();
    setIsSending(true);
    try {
      await forgotPassword({ email });
      setModalConfig({
        iconName: "confirmed",
        title: "Solicitação recebida",
        description:
          "Se os dados informados estiverem cadastrados, enviaremos um link para você criar uma nova senha.",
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
          "Não foi possível enviar o link de redefinição. Tente novamente em instantes.",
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
        description="Informe seu e-mail ou telefone. Vamos enviar um link para você criar uma nova senha."
      />
      <FormField
        label="E-mail ou telefone"
        placeholder="E-mail ou telefone"
        value={destination}
        onChangeText={setDestination}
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
    gap: 10,
    marginVertical: 20,
  },
  infoBox: {
    marginTop: 2,
    borderWidth: 1,
    borderColor: "#C7BFFF",
    borderRadius: 14,
    padding: 14,
    backgroundColor: "#F0EDFF",
  },
  infoText: {
    color: "#291C7A",
    fontFamily: "Montserrat_400Regular",
    fontSize: 13,
    lineHeight: 18,
  },
});
