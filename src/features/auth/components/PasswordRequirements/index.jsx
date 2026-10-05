import { StyleSheet, Text, View } from "react-native";
import {
  PASSWORD_TOO_LONG_MESSAGE,
  validateNewPassword,
} from "@/features/auth/password-policy";
import { colors, fontVariants, typography } from "@/theme";

// Indicador da composição da nova senha (TASK-AUTH-020). Lista, enquanto o
// usuário digita, os requisitos que ainda faltam e o excesso de tamanho. Usar
// abaixo do campo da senha criada no cadastro e da nova senha na alteração e na
// redefinição; nunca no login. O valor digitado não aparece no texto.
export default function PasswordRequirements({ value }) {
  if (!value) return null;

  const { tooLong, missingRequirements } = validateNewPassword(value);
  const messages = [
    ...(tooLong ? [PASSWORD_TOO_LONG_MESSAGE] : []),
    ...missingRequirements.map((requirement) => requirement.message),
  ];

  if (!messages.length) return null;

  return (
    <View accessibilityLiveRegion="polite" style={styles.container}>
      {messages.map((message) => (
        <Text key={message} style={styles.item}>
          {message}
        </Text>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 4,
    marginTop: -2,
  },
  item: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.status.dangerText,
  },
});
