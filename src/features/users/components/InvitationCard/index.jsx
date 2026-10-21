import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  describeInvitationTimes,
  describeJobAndSector,
  getInvitationBadge,
} from "@/features/users/user-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Convite pendente (USR 08): e-mail, vínculo, datas, situação e as duas ações.
 * O convite não tem nome, porque o convidado ainda não fez o autocadastro.
 *
 * @param {"resend" | "cancel" | null} [busyAction] ação em andamento neste
 *   convite. Enquanto houver uma, as duas ficam bloqueadas.
 */
export default function InvitationCard({ invitation, busyAction, disabled, onResend, onCancel }) {
  const badge = getInvitationBadge(invitation.status);
  const isBusy = Boolean(busyAction);

  return (
    <View
      accessibilityLabel={`${invitation.email}, ${badge.label}`}
      style={styles.card}
    >
      <View style={styles.headerRow}>
        <Text numberOfLines={1} style={styles.email}>
          {invitation.email}
        </Text>
        <StatusBadge
          background={badge.background}
          color={badge.color}
          label={badge.label}
          style={styles.badge}
        />
      </View>
      <Text style={styles.meta}>{describeJobAndSector(invitation, " • ")}</Text>
      <Text style={styles.times}>{describeInvitationTimes(invitation)}</Text>

      <View style={styles.actions}>
        <Button
          accessibilityLabel={`Reenviar convite para ${invitation.email}`}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={disabled || isBusy}
          label={busyAction === "resend" ? "Reenviando…" : "Reenviar convite"}
          onPress={() => onResend?.(invitation)}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.actionButton}
          textStyle={styles.actionText}
        />
        <Button
          accessibilityLabel={`Cancelar convite para ${invitation.email}`}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={disabled || isBusy}
          label={busyAction === "cancel" ? "Cancelando…" : "Cancelar convite"}
          onPress={() => onCancel?.(invitation)}
          size={BUTTON_SIZES.MEDIUM}
          style={[styles.actionButton, styles.cancelButton]}
          textStyle={[styles.actionText, styles.cancelText]}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 6,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 10 },
  email: {
    ...typography.p,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.text.primary,
  },
  badge: { minHeight: 22, paddingVertical: 2 },
  meta: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  times: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  actions: { marginTop: 8, flexDirection: "row", gap: 10 },
  actionButton: { flex: 1, borderRadius: 8, paddingHorizontal: 8 },
  actionText: { ...typography.p },
  cancelButton: { borderColor: colors.status.dangerBorder },
  cancelText: { color: colors.status.danger },
});
