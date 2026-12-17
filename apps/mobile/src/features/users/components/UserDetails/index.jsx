import { Pressable, StyleSheet, Text, View } from "react-native";
import { avatarColor } from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import UserActionButton from "@/features/users/components/UserActionButton";
import {
  formatAddress,
  formatCpf,
  formatPhone,
  getDisplayName,
  getInitials,
  getUserListBadge,
} from "@/features/users/user-presentation";
import { USER_STATUS } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

/**
 * Grupos de "Dados do usuário" (USR 15.36 a 15.38). Linha sem valor não
 * aparece, nem grupo sem linha: o gestor pode não existir, e o endereço vem
 * omitido para quem não tem `users.personalData.read`. O CPF, o e-mail e o
 * telefone mascarados aparecem como vieram do servidor (ADR-055).
 *
 * Do usuário inativo, só o contato e o motivo, sem vínculo, CPF nem endereço,
 * mesmo que a resposta os traga (USR 15.38; SPEC-015, research D16).
 */
function buildDetailGroups(user) {
  const contact = [
    "Contato",
    [
      ["E-mail", user.email ?? user.maskedEmail],
      ["Telefone", user.phone ? formatPhone(user.phone) : user.maskedPhone],
    ],
  ];
  const groups =
    user.status === USER_STATUS.INACTIVE
      ? [contact, ["Inativação", [["Motivo", user.inactivationReason]]]]
      : [
          [
            "Onde trabalha",
            [
              ["Propriedade", user.officialLink?.property?.name],
              ["Gestor", user.manager?.name],
              ["Setor", user.officialLink?.sector?.name],
            ],
          ],
          contact,
          [
            "Dados pessoais",
            [
              ["CPF", user.cpf ? formatCpf(user.cpf) : user.maskedCpf],
              ["Endereço", formatAddress(user.address)],
            ],
          ],
        ];

  return groups
    .map(([title, rows]) => ({ title, rows: rows.filter(([, value]) => Boolean(value)) }))
    .filter(({ rows }) => rows.length > 0);
}

function describeDetails(user) {
  if (user.status === USER_STATUS.INACTIVE) return "Contato e motivo da inativação.";

  return user.maskedEmail || user.maskedPhone || user.maskedCpf
    ? "Onde trabalha e parte do contato e do CPF."
    : "Contato, onde trabalha e dados pessoais.";
}

function InactiveNotice() {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.notice}>
      <Icon color={colors.wireframe.badgePendingText} name="alert-triangle" size={20} />
      <View style={styles.noticeTexts}>
        <Text style={styles.noticeTitle}>Usuário inativo</Text>
        <Text style={styles.noticeDescription}>
          O acesso deste usuário está bloqueado. Alguns dados ficam escondidos.
        </Text>
      </View>
    </View>
  );
}

function UserSummary({ user }) {
  const badge = getUserListBadge(user.status);
  const jobTitle = user.officialLink?.jobTitle?.name;
  const avatarBackground = user.name ? avatarColor(user.name) : colors.palette.grey[500];

  return (
    <View style={[styles.card, styles.summary]}>
      <View
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
        style={[styles.avatar, { backgroundColor: avatarBackground }]}
      >
        <Text style={styles.initials}>{getInitials(user)}</Text>
      </View>
      <View style={styles.summaryTexts}>
        <View style={styles.nameRow}>
          <Text style={styles.name}>{getDisplayName(user)}</Text>
          <StatusBadge
            background={badge.background}
            color={badge.color}
            label={badge.label}
            style={styles.badge}
            textStyle={styles.badgeText}
          />
        </View>
        {jobTitle ? <Text style={styles.jobTitle}>{jobTitle}</Text> : null}
      </View>
    </View>
  );
}

/** Linha que abre outra tela, como "Transferir usuário" (USR 15.36). */
function ActionRow({ label, description, icon, accessibilityHint, onPress }) {
  return (
    <Pressable
      accessibilityHint={accessibilityHint}
      accessibilityLabel={label}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.card, styles.actionCard, pressed && styles.pressed]}
    >
      <View style={styles.actionIcon}>
        <Icon color={colors.brand.primary} name={icon} size={20} />
      </View>
      <View style={styles.actionTexts}>
        <Text numberOfLines={1} style={styles.actionTitle}>
          {label}
        </Text>
        <Text style={styles.actionDescription}>{description}</Text>
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

/** Bloco do fim da tela: título, o efeito da ação e o botão. */
function ActionBlock({ title, description, children }) {
  return (
    <View style={[styles.card, styles.block]}>
      <Text accessibilityRole="header" style={styles.blockTitle}>
        {title}
      </Text>
      <Text style={styles.blockDescription}>{description}</Text>
      {children}
    </View>
  );
}

/**
 * Detalhe do usuário (USR 15.36 a 15.39). Sem "Editar": a edição dos dados de
 * outro usuário não entra no MVP (ADR-034).
 *
 * @param {boolean} canInactivate se o bloco "Inativar usuário" deve aparecer —
 *   já considera a permissão e a situação.
 * @param {boolean} canTransfer se "Transferir usuário" deve aparecer — também
 *   já considera permissões e situação (TASK-USER-018).
 * @param {() => void} [onReactivate] "Reativar usuário" no detalhe do inativo
 *   (USR 15.38). É da SPEC-016, que confere `users.users.reactivate`; sem ele,
 *   nenhuma ação de reativar aparece.
 */
export default function UserDetails({
  user,
  canInactivate,
  onInactivate,
  canTransfer,
  onTransfer,
  onReactivate,
}) {
  const isInactive = user.status === USER_STATUS.INACTIVE;
  const groups = buildDetailGroups(user);

  return (
    <View style={styles.container}>
      {isInactive ? <InactiveNotice /> : null}

      <UserSummary user={user} />

      {groups.length > 0 ? (
        <View style={[styles.card, styles.block]}>
          <Text accessibilityRole="header" style={styles.blockTitle}>
            Dados do usuário
          </Text>
          <Text style={styles.detailsDescription}>{describeDetails(user)}</Text>
          {groups.map(({ title, rows }, index) => (
            <View key={title} style={styles.group}>
              {/* No inativo, só há divisória acima do contato (USR 15.38). */}
              {(isInactive ? index === 0 : index > 0) ? <View style={styles.divider} /> : null}
              <Text accessibilityRole="header" style={styles.groupTitle}>
                {title}
              </Text>
              <View style={styles.rows}>
                {rows.map(([label, value]) => (
                  <View key={label} style={styles.row}>
                    <Text style={styles.rowLabel}>{label}</Text>
                    <Text selectable style={styles.rowValue}>
                      {value}
                    </Text>
                  </View>
                ))}
              </View>
            </View>
          ))}
        </View>
      ) : null}

      {canTransfer ? (
        <ActionRow
          accessibilityHint="Abre a escolha do novo vínculo"
          description="Mudar propriedade, setor ou cargo."
          icon="refresh"
          label="Transferir usuário"
          onPress={onTransfer}
        />
      ) : null}

      {canInactivate ? (
        <ActionBlock
          description="O acesso é bloqueado e o usuário sai das listas. O histórico é mantido e dá para reativar depois."
          title="Inativar usuário"
        >
          <Button
            accessibilityHint="Abre o formulário de inativação"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Inativar"
            onPress={onInactivate}
            size={BUTTON_SIZES.LARGE}
            style={styles.inactivate}
            textStyle={styles.inactivateText}
          />
        </ActionBlock>
      ) : null}

      {isInactive && onReactivate ? (
        <ActionBlock
          description="O usuário volta a ter acesso e recebe por e-mail uma senha temporária. Ele não volta para o lugar nem para as responsabilidades de antes."
          title="Reativar usuário"
        >
          <UserActionButton label="Reativar usuário" onPress={onReactivate} primary />
        </ActionBlock>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  pressed: { opacity: 0.72 },
  notice: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    borderRadius: 12,
    backgroundColor: colors.wireframe.stateWarningSurface,
  },
  noticeTexts: { flex: 1, gap: 4 },
  noticeTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.wireframe.badgePendingText,
  },
  noticeDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.badgePendingText,
  },
  summary: { flexDirection: "row", alignItems: "center", gap: 12 },
  avatar: {
    width: 48,
    height: 48,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 24,
  },
  initials: {
    ...fontVariants.inter.semiBold,
    fontSize: 24,
    lineHeight: 28,
    color: colors.text.onBrand,
  },
  summaryTexts: { flex: 1, minWidth: 0, gap: 4 },
  nameRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  name: {
    ...fontVariants.inter.bold,
    flex: 1,
    fontSize: 20,
    lineHeight: 29,
    color: colors.palette.grey[900],
  },
  badge: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 11, lineHeight: 16 },
  jobTitle: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  block: { gap: 12 },
  blockTitle: {
    ...fontVariants.inter.bold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  blockDescription: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  detailsDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  group: { gap: 12 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  groupTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
    textTransform: "uppercase",
  },
  rows: { gap: 8 },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
    textAlign: "right",
  },
  actionCard: { paddingVertical: 28, flexDirection: "row", alignItems: "center", gap: 12 },
  actionIcon: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  actionTexts: { flex: 1, minWidth: 0, gap: 4 },
  actionTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  actionDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  inactivate: {
    borderWidth: 1.5,
    borderColor: colors.palette.red[700],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  inactivateText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.palette.red[700],
  },
});
