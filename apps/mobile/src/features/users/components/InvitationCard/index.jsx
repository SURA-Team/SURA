import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  describeInvitationTimes,
  describeJobAndSector,
  getInvitationBadge,
} from "@/features/users/user-presentation";
import { colors, fontVariants } from "@/theme";

/**
 * Convite pendente (USR 08 revisado, TASK-USER-025): e-mail, vínculo, datas,
 * situação com selo de contorno e as duas ações, "Reenviar convite" em fundo
 * lilás e "Cancelar convite" só em texto vermelho.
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
          style={[styles.badge, badge.border && { borderWidth: 1, borderColor: badge.border }]}
          textStyle={styles.badgeText}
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
          style={styles.resendButton}
          textStyle={styles.actionText}
        />
        <Button
          accessibilityLabel={`Cancelar convite para ${invitation.email}`}
          buttonStyle={BUTTON_STYLES.CLEAR}
          disabled={disabled || isBusy}
          label={busyAction === "cancel" ? "Cancelando…" : "Cancelar convite"}
          onPress={() => onCancel?.(invitation)}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.cancelButton}
          textStyle={[styles.actionText, styles.cancelText]}
        />
      </View>
    </View>
  );
}

// Medidas e cores do card do USR 08 revisado.
const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 8,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  headerRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  email: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 14,
    color: colors.palette.grey[900],
  },
  badge: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 3, borderRadius: 999 },
  badgeText: { ...fontVariants.inter.medium, fontSize: 12, lineHeight: 15 },
  meta: { ...fontVariants.inter.regular, fontSize: 13, color: colors.palette.grey[900] },
  times: { ...fontVariants.inter.regular, fontSize: 12, color: colors.palette.grey[500] },
  actions: { flexDirection: "row", alignItems: "center", gap: 8 },
  resendButton: {
    flex: 1,
    alignSelf: "auto",
    paddingVertical: 10,
    borderRadius: 8,
    borderColor: colors.palette.primary[50],
    backgroundColor: colors.palette.primary[50],
  },
  cancelButton: { alignSelf: "auto", paddingHorizontal: 12, paddingVertical: 10, borderRadius: 8 },
  actionText: { ...fontVariants.inter.medium, fontSize: 13, color: colors.brand.primary },
  cancelText: { color: colors.status.expiredBadgeText },
});
