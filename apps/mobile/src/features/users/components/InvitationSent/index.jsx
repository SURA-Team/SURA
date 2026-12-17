import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { formatDate } from "@/features/users/user-presentation";
import { colors, fontVariants } from "@/theme";

/**
 * "Convite enviado!" (USR 15.33). Só aparece depois da resposta de sucesso do
 * `inviteUser`, com o resumo do que foi enviado.
 */
export default function InvitationSent({ invitedUser, onInviteAnother, onBackToUsers }) {
  const link = invitedUser.officialLink;
  const summary = [
    ["Propriedade", link?.property?.name],
    ["Setor", link?.sector?.name],
    ["Cargo", link?.jobTitle?.name],
    ["Admissão", formatDate(invitedUser.admissionDate)],
  ];

  return (
    <View accessibilityLiveRegion="polite" style={styles.card}>
      <View style={styles.icon}>
        <Icon color={colors.status.successText} name="check-circle" size={32} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        Convite enviado!
      </Text>
      <Text style={styles.description}>
        {`Enviamos o e-mail para ${invitedUser.email}: o convite e a senha temporária de primeiro acesso. Quando ele concluir o cadastro, o acesso será liberado.`}
      </Text>

      <View style={styles.summary}>
        {summary.map(([label, value]) => (
          <View key={label} style={styles.summaryRow}>
            <Text style={styles.summaryLabel}>{label}</Text>
            <Text style={styles.summaryValue}>{value}</Text>
          </View>
        ))}
      </View>

      <Button
        label="Convidar outro colaborador"
        onPress={onInviteAnother}
        size={BUTTON_SIZES.LARGE}
        style={styles.button}
        textStyle={styles.buttonText}
      />
      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        label="Voltar para usuários"
        onPress={onBackToUsers}
        size={BUTTON_SIZES.LARGE}
        style={[styles.button, styles.outlineButton]}
        textStyle={styles.buttonText}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 24,
    gap: 14,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  icon: {
    width: 64,
    height: 64,
    alignItems: "center",
    alignSelf: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.status.successBackground,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  summary: {
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  summaryRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  summaryLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  summaryValue: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
    textAlign: "right",
  },
  button: { borderRadius: 12 },
  outlineButton: { borderWidth: 1.5 },
  buttonText: { ...fontVariants.inter.semiBold, lineHeight: 20 },
});
