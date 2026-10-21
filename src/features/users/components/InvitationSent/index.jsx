import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { formatDate } from "@/features/users/user-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * "Convite enviado!" (USR 02.3). Só aparece depois da resposta de sucesso do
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
        <Icon name="confirmed" size={64} />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        Convite enviado!
      </Text>
      <Text style={styles.description}>
        Enviamos o e-mail para <Text style={styles.strong}>{invitedUser.email}</Text>: o convite e a
        senha temporária de primeiro acesso. Quando ele concluir o cadastro, o acesso será liberado.
      </Text>

      <View style={styles.summary}>
        {summary.map(([label, value]) => (
          <View key={label} style={styles.summaryRow}>
            <Text style={styles.summaryLabel}>{label}</Text>
            <Text style={styles.summaryValue}>{value}</Text>
          </View>
        ))}
      </View>

      <View style={styles.actions}>
        <Button
          iconLeft="plus"
          label="Convidar outro colaborador"
          onPress={onInviteAnother}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Voltar para usuários"
          onPress={onBackToUsers}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 20,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  icon: { alignItems: "center" },
  title: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  strong: { ...fontVariants.inter.bold, color: colors.text.input },
  summary: {
    marginTop: 4,
    paddingTop: 12,
    gap: 8,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  summaryRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  summaryLabel: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  summaryValue: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.text.input,
    textAlign: "right",
  },
  actions: { marginTop: 8, gap: 10 },
  button: { borderRadius: 8 },
});
