import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  PASSWORD_TOO_LONG_MESSAGE,
  getPasswordRequirementsStatus,
  getPasswordStrength,
  isPasswordTooLong,
} from "@/features/auth/password-policy";
import { colors, fontVariants, typography } from "@/theme";

const STRENGTH_COLORS = Object.freeze({
  1: colors.status.dangerText,
  2: colors.palette.yellow[600],
  3: colors.palette.green[600],
});

// Indicador da nova senha do frame AUTH 03.3 (TASK-AUTH-020 e TASK-AUTH-033):
// força da senha e a lista "Sua senha precisa ter:", com cada requisito
// marcado como atendido ou pendente enquanto o usuário digita. Usar abaixo dos
// campos da senha criada no cadastro e da nova senha na alteração e na
// redefinição; nunca no login. O valor digitado não aparece no texto.
// `showTooLong` desliga o aviso de tamanho quando o campo já mostra o erro.
export default function PasswordRequirements({ value, showTooLong = true }) {
  const strength = getPasswordStrength(value);
  const requirements = getPasswordRequirementsStatus(value);
  const strengthColor = STRENGTH_COLORS[strength.level];

  return (
    <View style={styles.container}>
      <View style={styles.strengthHeader}>
        <Text style={styles.strengthTitle}>Força da senha</Text>
        {strength.label ? (
          <Text
            accessibilityLiveRegion="polite"
            style={[styles.strengthLabel, { color: strengthColor }]}
          >
            {strength.label}
          </Text>
        ) : null}
      </View>
      <View style={styles.strengthBar}>
        {[1, 2, 3].map((segment) => (
          <View
            key={segment}
            style={[
              styles.strengthSegment,
              segment <= strength.level && { backgroundColor: strengthColor },
            ]}
          />
        ))}
      </View>

      {showTooLong && isPasswordTooLong(value) ? (
        <Text accessibilityLiveRegion="polite" style={styles.tooLong}>
          {PASSWORD_TOO_LONG_MESSAGE}
        </Text>
      ) : null}

      <Text style={styles.listTitle}>Sua senha precisa ter:</Text>
      <View accessibilityLiveRegion="polite" style={styles.list}>
        {requirements.map((requirement) => (
          <View
            key={requirement.id}
            accessible
            // O leitor de tela ouve a regra pendente como a mensagem da seção 4.
            accessibilityLabel={requirement.met ? `${requirement.label}: atendido` : requirement.message}
            style={styles.item}
          >
            <Icon
              name={requirement.met ? "check-circle-fill" : "close-circle-fill"}
              size={16}
              color={requirement.met ? colors.palette.green[600] : colors.icon.faint}
            />
            <Text style={styles.itemText}>{requirement.label}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 8 },
  strengthHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  strengthTitle: {
    ...typography.small,
    ...fontVariants.montserrat.medium,
    color: colors.text.input,
  },
  strengthLabel: {
    ...typography.small,
    ...fontVariants.montserrat.semiBold,
  },
  strengthBar: { flexDirection: "row", gap: 8 },
  strengthSegment: {
    flex: 1,
    height: 4,
    borderRadius: 2,
    backgroundColor: colors.border.default,
  },
  tooLong: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.status.dangerText,
  },
  listTitle: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    marginTop: 8,
    color: colors.text.secondary,
  },
  list: { gap: 8 },
  item: { flexDirection: "row", alignItems: "center", gap: 8 },
  itemText: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
  },
});
