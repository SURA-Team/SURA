import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { rowDivider } from "@/features/chat/components/ChatParts";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  counterpartNameOf,
  formatCount,
  formatLastActivity,
} from "@/features/chat/conversation-presentation";
import {
  excerptOf,
  requestCountTitleOf,
  requestSendersSummaryOf,
  senderDetailOf,
} from "@/features/chat/request-model";
import { colors, fontVariants, typography } from "@/theme";

// Peças de Solicitações e do perfil restrito (SPEC-023; CHAT 23.01 a 23.21):
// as abas com contador, o cartão da lista principal, a linha da solicitação,
// os filtros Sede e Hotel e as faixas de aviso.

/**
 * Abas em pílula, como "Conversas | Solicitações" e "Novas | Arquivadas"
 * (CHAT 23.01, 23.02 e 23.11). O contador fica azul na aba ativa e vermelho
 * na outra, como nos frames.
 *
 * @param {{ value: string, label: string, count?: number }[]} tabs
 */
export function PillTabs({ tabs, value, onChange, accessibilityLabel }) {
  return (
    <View accessibilityLabel={accessibilityLabel} accessibilityRole="tablist" style={styles.tabs}>
      {tabs.map((tab) => {
        const selected = tab.value === value;

        return (
          <Pressable
            accessibilityLabel={tab.count ? `${tab.label}, ${tab.count}` : tab.label}
            accessibilityRole="tab"
            accessibilityState={{ selected }}
            key={tab.value}
            onPress={() => (selected ? undefined : onChange?.(tab.value))}
            style={[styles.tab, selected && styles.tabSelected]}
          >
            <Text style={[styles.tabLabel, selected && styles.tabLabelSelected]}>{tab.label}</Text>
            {tab.count ? (
              <View style={[styles.count, selected ? styles.countSelected : styles.countOther]}>
                <Text style={styles.countText}>{formatCount(tab.count)}</Text>
              </View>
            ) : null}
          </Pressable>
        );
      })}
    </View>
  );
}

/** "3 solicitações de conversa" com os remetentes, na lista principal (CHAT 23.01). */
export function RequestSummaryCard({ count, preview, onPress }) {
  if (!count) return null;

  return (
    <Pressable
      accessibilityHint="Abre Solicitações"
      accessibilityLabel={`${requestCountTitleOf(count)}. ${requestSendersSummaryOf(preview, count)}`}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.summary, pressed && styles.pressed]}
    >
      <ConversationIcon presentation={{ icon: "inbox", avatar: null }} size={40} />
      <View style={styles.summaryTexts}>
        <Text style={styles.summaryTitle}>{requestCountTitleOf(count)}</Text>
        <Text numberOfLines={1} style={styles.summaryNames}>
          {requestSendersSummaryOf(preview, count)}
        </Text>
      </View>
      <Icon color={colors.brand.primary} name="chevron-right" size={20} />
    </Pressable>
  );
}

/**
 * Linha da solicitação (CHAT 23.02 e 23.11): foto ou iniciais, nome (com
 * "(inativo)"), hora da última atividade, cargo e propriedade e o começo da
 * primeira mensagem entre aspas.
 */
export function RequestRow({ request, onPress, isLast = false }) {
  const { sender } = request;
  const name = counterpartNameOf(sender);
  const detail = senderDetailOf(sender);
  const excerpt = excerptOf(request);

  return (
    <Pressable
      accessibilityHint="Abre a solicitação"
      accessibilityLabel={[name, detail, excerpt].filter(Boolean).join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(request)}
      style={({ pressed }) => [styles.row, !isLast && rowDivider, pressed && styles.pressed]}
    >
      <Avatar colored name={sender?.name ?? ""} size={48} uri={sender?.photoUrl} />
      <View style={styles.rowTexts}>
        <View style={styles.rowTitleLine}>
          <Text numberOfLines={1} style={styles.rowName}>
            {name}
          </Text>
          <Text style={styles.rowTime}>{formatLastActivity(request.lastActivityAt)}</Text>
        </View>
        {detail ? (
          <Text numberOfLines={1} style={styles.rowDetail}>
            {detail}
          </Text>
        ) : null}
        {excerpt ? (
          <Text numberOfLines={1} style={styles.rowExcerpt}>
            {excerpt}
          </Text>
        ) : null}
      </View>
    </Pressable>
  );
}

/** "Todas", "Sede" e "Hotel" (CHAT 23.02 e 23.05). */
export function FilterPills({ options, value, onChange, disabled = false }) {
  return (
    <View accessibilityLabel="Filtrar por tipo de propriedade" style={styles.pills}>
      {options.map((option) => {
        const selected = option.value === value;

        return (
          <Pressable
            accessibilityRole="radio"
            accessibilityState={{ checked: selected, disabled }}
            disabled={disabled}
            key={option.label}
            onPress={() => onChange?.(option.value)}
            style={[styles.pill, selected && styles.pillSelected]}
          >
            {option.value ? (
              <Icon color={selected ? colors.text.onBrand : colors.palette.grey[600]} name="building" size={16} />
            ) : null}
            <Text style={[styles.pillLabel, selected && styles.pillLabelSelected]}>{option.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

/** Faixa lilás com ícone, como a de Arquivadas (CHAT 23.11). */
export function TintNote({ icon, message }) {
  return (
    <View style={styles.tintNote}>
      <Icon color={colors.brand.primary} name={icon} size={20} />
      <Text style={styles.tintText}>{message}</Text>
    </View>
  );
}

/**
 * Rodapé da solicitação aberta (CHAT 23.07 e 23.13): o texto e as ações que
 * `requestActionsOf` libera. `lock` troca o texto pelo aviso com o cadeado.
 */
export function RequestFooter({ intro, lock, actions, disabled, onAccept, onArchive, onDelete }) {
  const onlyDelete = actions && !actions.canAccept && !actions.canArchive;

  return (
    <View style={styles.footer}>
      {lock ? (
        <View style={styles.footerLock}>
          <Icon color={colors.icon.muted} name="lock" size={18} />
          <Text style={styles.footerText}>{lock}</Text>
        </View>
      ) : (
        <Text style={styles.footerText}>{intro}</Text>
      )}
      {actions?.canAccept ? (
        <Button disabled={disabled} label="Aceitar" onPress={onAccept} size={BUTTON_SIZES.LARGE} />
      ) : null}
      {onlyDelete ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          disabled={disabled}
          label="Excluir solicitação"
          onPress={onDelete}
          size={BUTTON_SIZES.LARGE}
        />
      ) : (
        <View style={styles.footerRow}>
          {actions?.canArchive ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              disabled={disabled}
              label="Arquivar"
              onPress={onArchive}
              size={BUTTON_SIZES.LARGE}
              style={styles.footerHalf}
            />
          ) : null}
          {actions?.canDelete ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              disabled={disabled}
              label="Excluir"
              onPress={onDelete}
              size={BUTTON_SIZES.LARGE}
              style={styles.footerHalf}
            />
          ) : null}
        </View>
      )}
    </View>
  );
}

/** Faixa amarela da pessoa restrita, com "Autorizar continuação" (CHAT 23.17). */
export function AuthorizeBanner({ message, actionLabel, onPress, disabled, busy }) {
  return (
    <View style={styles.authorize}>
      <View style={styles.authorizeLine}>
        <Icon color={colors.status.warningText} name="shield-check" size={20} />
        <Text style={styles.authorizeText}>{message}</Text>
      </View>
      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        disabled={disabled}
        label={actionLabel}
        loading={busy}
        onPress={onPress}
        size={BUTTON_SIZES.LARGE}
        style={styles.authorizeButton}
        textStyle={styles.authorizeButtonText}
      />
    </View>
  );
}

// Nome e linhas de apoio dos frames do Chat; não estão nas escalas do tema.
const NAME_TEXT = { fontSize: 16, lineHeight: 23 };
const DETAIL_TEXT = { fontSize: 13, lineHeight: 19 };

const styles = StyleSheet.create({
  pressed: { opacity: 0.72 },
  tabs: {
    flexDirection: "row",
    padding: 4,
    gap: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tab: {
    flex: 1,
    minHeight: 44,
    borderRadius: 10,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  tabSelected: { backgroundColor: colors.surface.default },
  tabLabel: { ...typography.p, ...fontVariants.inter.medium, color: colors.text.secondary },
  tabLabelSelected: { ...fontVariants.inter.semiBold, color: colors.brand.primary },
  count: { minWidth: 24, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 10, alignItems: "center" },
  countSelected: { backgroundColor: colors.brand.primary },
  countOther: { backgroundColor: colors.palette.red[700] },
  countText: { fontSize: 11, lineHeight: 16, ...fontVariants.inter.bold, color: colors.text.onBrand },
  summary: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    backgroundColor: colors.palette.primary[50],
  },
  summaryTexts: { flex: 1, minWidth: 0, gap: 2 },
  summaryTitle: { ...NAME_TEXT, ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  summaryNames: { ...DETAIL_TEXT, ...fontVariants.inter.regular, color: colors.palette.grey[600] },
  row: { minHeight: 80, paddingVertical: 12, flexDirection: "row", alignItems: "flex-start", gap: 12 },
  rowTexts: { flex: 1, minWidth: 0, gap: 2 },
  rowTitleLine: { flexDirection: "row", alignItems: "center", gap: 6 },
  rowName: { ...NAME_TEXT, ...fontVariants.inter.semiBold, flex: 1, minWidth: 0, color: colors.palette.grey[900] },
  rowTime: { ...DETAIL_TEXT, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  rowDetail: { ...DETAIL_TEXT, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  rowExcerpt: { ...DETAIL_TEXT, ...fontVariants.inter.regular, color: colors.palette.grey[900] },
  pills: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  pill: {
    minHeight: 44,
    paddingHorizontal: 12,
    borderRadius: 22,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  pillSelected: { backgroundColor: colors.brand.primary, borderColor: colors.brand.primary },
  pillLabel: { ...DETAIL_TEXT, ...fontVariants.inter.medium, color: colors.text.secondary },
  pillLabelSelected: { color: colors.text.onBrand },
  tintNote: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tintText: { ...DETAIL_TEXT, ...fontVariants.inter.medium, flex: 1, color: colors.brand.deep },
  footer: {
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  footerLock: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  footerText: { ...typography.small, ...fontVariants.inter.regular, flex: 1, color: colors.text.secondary },
  footerRow: { flexDirection: "row", gap: 12 },
  footerHalf: { flex: 1 },
  authorize: {
    marginHorizontal: 12,
    marginTop: 8,
    padding: 14,
    gap: 12,
    borderRadius: 14,
    backgroundColor: colors.status.warningBackground,
  },
  authorizeLine: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  authorizeText: { ...typography.small, ...fontVariants.inter.medium, flex: 1, color: colors.status.warningText },
  authorizeButton: { borderColor: colors.status.warningText },
  authorizeButtonText: { color: colors.status.warningText },
});
