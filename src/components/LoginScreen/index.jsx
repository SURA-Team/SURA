import { useState } from "react";
import { Keyboard, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import AuthScreenHeader from "../AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "../Button";
import FormField from "../FormField";
import LoadingOverlay from "../LoadingOverlay";

export default function LoginScreen({ onSubmit, onForgotPassword, onHelp }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit() {
    if (isSubmitting) return;

    Keyboard.dismiss();
    setIsSubmitting(true);
    try {
      await onSubmit?.({ email, password });
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <View style={styles.container}>
      <AuthScreenHeader
        eyebrow="Seu espaço na Rede Andrade"
        title="Que bom ter você aqui"
        description="Use seu e-mail e sua senha para continuar."
      />
      <View style={styles.fieldsSection}>
        <FormField
          label="E-mail"
          placeholder="Digite seu e-mail"
          value={email}
          onChangeText={setEmail}
          keyboardType="email-address"
          autoCapitalize="none"
          autoComplete="email"
        />
        <FormField
          label="Senha"
          placeholder="Digite sua senha"
          value={password}
          onChangeText={setPassword}
          secureTextEntry
          autoCapitalize="none"
          autoComplete="current-password"
        />
      </View>
      <TouchableOpacity activeOpacity={0.7} onPress={onForgotPassword}>
        <Text style={styles.forgotLink}>Esqueci minha senha</Text>
      </TouchableOpacity>
      <Button
        label="Entrar"
        size={BUTTON_SIZES.LARGE}
        buttonStyle={BUTTON_STYLES.PRIMARY}
        onPress={handleSubmit}
      />
      <View style={styles.helpRow}>
        <Text style={styles.helpText}>Está com dificuldade? </Text>
        <TouchableOpacity activeOpacity={0.7} onPress={onHelp}>
          <Text style={styles.helpLink}>Fale com o suporte</Text>
        </TouchableOpacity>
      </View>

      <LoadingOverlay accessibilityLabel="Entrando" visible={isSubmitting} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  fieldsSection: { marginTop: -20, gap: 20, },
  forgotLink: {
    alignSelf: "flex-end",
    color: "#4A45C0",
    fontFamily: "Montserrat_500Medium",
    fontSize: 14,
    textDecorationLine: "underline",
  },
  helpRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    flexWrap: "wrap",
    marginTop: 2,
  },
  helpText: {
    color: "#4D5461",
    fontFamily: "Montserrat_400Regular",
    fontSize: 14,
  },
  helpLink: {
    color: "#4A45C0",
    fontFamily: "Montserrat_500Medium",
    fontSize: 14,
    textDecorationLine: "underline",
  },
});
