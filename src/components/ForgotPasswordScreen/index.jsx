import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "../AppModal";
import AuthScreenHeader from "../AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "../Button";
import FormField from "../FormField";

export default function ForgotPasswordScreen({ onBackToLogin }) {
  const [destination, setDestination] = useState("");
  const [isConfirmationVisible, setIsConfirmationVisible] = useState(false);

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
          onPress={() => setIsConfirmationVisible(true)}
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
        visible={isConfirmationVisible}
        iconName="confirmed"
        title="Link enviado"
        description="Enviamos um link para o e-mail ou telefone informado. Abra a mensagem para criar uma nova senha."
        primaryAction={{ label: "Fechar" }}
        secondaryAction={{
          label: "Reenviar link",
          closeOnPress: false,
        }}
        onRequestClose={() => setIsConfirmationVisible(false)}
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
