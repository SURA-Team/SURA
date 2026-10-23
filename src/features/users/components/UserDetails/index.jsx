import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  formatAddress,
  formatCpf,
  formatPhone,
  getDisplayName,
  getUserStatusPresentation,
} from "@/features/users/user-presentation";
import { USER_STATUS } from "@/services/users/users-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

function DetailItem({ label, value }) {
  return (
    <View style={styles.detailItem}>
      <Text style={styles.detailLabel}>{label}</Text>
      <Text selectable style={styles.detailValue}>
        {value}
      </Text>
    </View>
  );
}

/**
 * Linhas de "Dados do usuário", na ordem do USR 04. Linha sem valor não
 * aparece: o gestor pode não existir, e CPF e endereço vêm omitidos para quem
 * não tem `users.personalData.read`. Do usuário inativo, só propriedade do
 * vínculo, e-mail e telefone, sem dados restritos (USR 04.4 na Especificação
 * de UX/UI — Usuários), mesmo que a resposta os traga.
 */
function buildDetailRows(user) {
  if (user.status === USER_STATUS.INACTIVE) {
    return [
      ["Propriedade do vínculo", user.officialLink?.property?.name],
      ["E-mail", user.email],
      ["Telefone", user.phone ? formatPhone(user.phone) : ""],
    ].filter(([, value]) => Boolean(value));
  }

  return [
    ["Propriedade do vínculo", user.officialLink?.property?.name],
    ["Gestor", user.manager?.name],
    ["Setor", user.officialLink?.sector?.name],
    ["E-mail", user.email],
    ["Telefone", user.phone ? formatPhone(user.phone) : ""],
    ["CPF", user.cpf ? formatCpf(user.cpf) : ""],
    ["Endereço", formatAddress(user.address)],
  ].filter(([, value]) => Boolean(value));
}

/**
 * Detalhe do usuário (USR 04). Sem "Editar" nem histórico, que são do recorte
 * posterior.
 *
 * @param {boolean} canInactivate se "Inativar usuário" deve aparecer — já
 *   considera a permissão e a situação.
 * @param {boolean} canTransfer se "Transferir usuário" deve aparecer — também
 *   já considera permissões e situação (TASK-USER-018).
 */
export default function UserDetails({ user, canInactivate, onInactivate, canTransfer, onTransfer }) {
  const status = getUserStatusPresentation(user.status);
  const isInactive = user.status === USER_STATUS.INACTIVE;
  const hasRestrictedData = !isInactive && Boolean(user.cpf || user.address);
  const rows = buildDetailRows(user);

  return (
    <View style={styles.container}>
      {isInactive ? (
        <InlineAlert
          description="O acesso deste usuário está bloqueado. Dados restritos não são exibidos."
          title="Usuário inativo"
          tone={ALERT_TONES.WARNING}
        />
      ) : null}

      <View style={styles.card}>
        <View style={styles.summary}>
          <Text style={styles.eyebrow}>USUÁRIO</Text>
          <View style={styles.titleRow}>
            <Text style={styles.name}>{getDisplayName(user)}</Text>
            <StatusBadge background={status.background} color={status.color} label={status.label} />
          </View>
          {user.officialLink?.jobTitle?.name ? (
            <View style={styles.chip}>
              <Text style={styles.chipLabel}>Cargo</Text>
              <Text style={styles.chipValue}>{user.officialLink.jobTitle.name}</Text>
            </View>
          ) : null}
        </View>

        {canTransfer ? (
          <Button
            accessibilityHint="Abre a escolha do novo vínculo"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconLeft="transfer"
            iconSize={18}
            label="Transferir usuário"
            onPress={onTransfer}
            size={BUTTON_SIZES.LARGE}
            style={styles.inactivateButton}
          />
        ) : null}

        {canInactivate ? (
          <Button
            accessibilityHint="Abre o formulário de inativação"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconColor={colors.status.danger}
            iconLeft="minus-circle"
            iconSize={18}
            label="Inativar usuário"
            onPress={onInactivate}
            size={BUTTON_SIZES.LARGE}
            style={styles.inactivateButton}
            textStyle={styles.inactivateText}
          />
        ) : null}
      </View>

      <View style={styles.card}>
        <View style={styles.sectionHeading}>
          <Text style={styles.sectionTitle}>Dados do usuário</Text>
          <Text style={styles.sectionDescription}>
            {hasRestrictedData ? "Contato, vínculo e endereço." : "Contato e vínculo."}
          </Text>
        </View>
        <View style={styles.divider} />
        <View>
          {rows.map(([label, value]) => (
            <DetailItem key={label} label={label} value={value} />
          ))}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    gap: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  summary: { gap: 8 },
  eyebrow: {
    ...typography.small,
    ...fontVariants.inter.bold,
    letterSpacing: 1,
    color: colors.brand.eyebrow,
  },
  titleRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
  },
  name: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    flex: 1,
    color: colors.text.input,
  },
  chip: {
    alignSelf: "flex-start",
    flexDirection: "row",
    gap: 6,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    backgroundColor: colors.surface.tintStrong,
  },
  chipLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  chipValue: {
    ...typography.small,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  inactivateButton: { borderRadius: 8, borderColor: colors.status.dangerBorder },
  inactivateText: { color: colors.status.danger },
  sectionHeading: { gap: 3 },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
  },
  sectionDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  divider: { height: 1, backgroundColor: colors.border.subtle },
  detailItem: { paddingVertical: 7, gap: 2 },
  detailLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  detailValue: {
    ...typography.p,
    ...fontVariants.inter.medium,
    fontSize: 15,
    color: colors.text.input,
  },
});
