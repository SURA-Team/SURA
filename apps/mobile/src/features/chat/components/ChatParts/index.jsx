import { useEffect } from "react";
import { Platform, Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

// Peças que se repetem nos frames do Chat (CHAT 22.01 a 22.29): o cartão das
// listas, o rótulo de seção, a barra fixa no rodapé, a faixa de sem conexão, o
// aviso flutuante, a etiqueta de tipo e as marcas de seleção.

/** Cartão branco com borda que agrupa as linhas de uma lista. */
export function ListCard({ children, accessibilityLabel, style }) {
  return (
    <View accessibilityLabel={accessibilityLabel} style={[styles.listCard, style]}>
      {children}
    </View>
  );
}

/**
 * Rótulo em maiúsculas acima de uma lista: "COLEGAS · 3", "PARTICIPANTES · 5".
 *
 * @param {object} [labelStyle] opcional: ajuste do texto, como o "6 conversas" preto e
 * maior da lista (CHAT 22.01).
 */
export function SectionLabel({ children, right, style, labelStyle }) {
  return (
    <View style={[styles.sectionRow, style]}>
      <Text accessibilityRole="header" style={[styles.sectionLabel, labelStyle]}>
        {children}
      </Text>
      {right}
    </View>
  );
}

/** Legenda centralizada abaixo de uma lista ou de um botão. */
export function Caption({ children, style }) {
  return <Text style={[styles.caption, style]}>{children}</Text>;
}

/**
 * Barra fixa no rodapé, fora da rolagem, com a ação principal, uma ação
 * secundária opcional e uma legenda (CHAT 22.01, 22.07, 22.17 e 22.21).
 * `note`, opcional, fica acima do botão, como o aviso do limite de categorias
 * (SPEC-034, CHAT 34.20). Com `children`, a barra mostra os botões de quem usa
 * (TAR 36.11 a 36.14).
 *
 * O branco segue abaixo da barra, pela área do gesto do sistema, até o fim da tela
 * (TAR 38.11 a 38.15). Só aparece onde o espaço de baixo fica dentro da tela, no
 * `contentStyle` da rota, como no layout de Tarefas.
 */
export function ActionBar({ action, secondaryAction, caption, note, children }) {
  return (
    <View style={styles.actionBar}>
      <View style={styles.actionBarContent}>
        {note ? <Text style={styles.actionBarNote}>{note}</Text> : null}
        {children ?? (
          <Button size={BUTTON_SIZES.LARGE} style={styles.actionButton} {...action} />
        )}
        {secondaryAction ? (
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
            {...secondaryAction}
          />
        ) : null}
        {caption ? <Caption>{caption}</Caption> : null}
      </View>
      {/* Na web não há área do gesto, e o branco aumentaria a altura da página. */}
      {Platform.OS === "web" ? null : (
        <View pointerEvents="none" style={styles.actionBarFill} testID="action-bar-fill" />
      )}
    </View>
  );
}

/**
 * Faixa escura de sem conexão no topo da tela (CHAT 22.21 e 22.29).
 *
 * @param {string} [icon] o padrão é o de sem conexão, `wifi-off`, em branco.
 * @param {object} [style] opcional: ajuste da faixa, como o recuo 14/12, o espaço
 * de 10 e o ícone no alto das telas de tarefas (TAR 36.09 e 36.16).
 * @param {object} [textStyle] opcional: ajuste do texto, pelo mesmo motivo. Sem
 * os dois, a faixa fica como no Chat.
 */
export function OfflineBanner({
  message,
  action,
  icon = "wifi-off",
  iconSize = 18,
  style,
  textStyle,
}) {
  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      style={[styles.offlineBanner, style]}
    >
      <Icon color={colors.text.onBrand} name={icon} size={iconSize} />
      <View style={styles.offlineTexts}>
        <Text style={[styles.offlineText, textStyle]}>{message}</Text>
        {/* Ação opcional, como "Tentar novamente" (PROP 09.13). */}
        {action ? (
          <Pressable accessibilityRole="button" hitSlop={8} onPress={action.onPress}>
            <Text style={styles.offlineAction}>{action.label}</Text>
          </Pressable>
        ) : null}
      </View>
    </View>
  );
}

/** Aviso com ícone dentro da tela, como o do canal geral (CHAT 22.14). */
export function InfoNote({ message, style }) {
  return (
    <View style={[styles.infoNote, style]}>
      <Icon color={colors.brand.primary} name="info" size={18} />
      <Text style={styles.infoText}>{message}</Text>
    </View>
  );
}

const FLOATING_NOTICE_DURATION = 4000;

export const FLOATING_NOTICE_TONES = Object.freeze({ SUCCESS: "success", ATTENTION: "attention" });

/**
 * Aviso flutuante que some sozinho, como "Grupo criado. Os participantes já
 * podem conversar." (CHAT 22.10). Quem usa guarda a mensagem e a apaga em
 * `onHide`, chamado depois de alguns segundos.
 *
 * @param {{ label: string, onPress: () => void }} [action] ação à direita, como
 * "Desfazer" (TAR 36.10). Sem ela, o aviso não recebe toque.
 * @param {"success" | "attention"} [tone] `FLOATING_NOTICE_TONES`.
 * @param {boolean} [isProminent] sombra, texto e ícone maiores dos avisos das tarefas
 * (TAR 36.10, 36.23 e 36.26). Com `action`, já vem ligado.
 * @param {number} [bottom] distância da base, para ficar acima da barra de ação.
 */
export function FloatingNotice({
  message,
  onHide,
  action,
  tone = FLOATING_NOTICE_TONES.SUCCESS,
  bottom,
  isProminent = Boolean(action),
  style,
}) {
  useEffect(() => {
    if (!message) return undefined;

    const timer = setTimeout(() => onHide?.(), FLOATING_NOTICE_DURATION);

    return () => clearTimeout(timer);
  }, [message, onHide]);

  if (!message) return null;

  return (
    <View
      accessibilityLiveRegion="polite"
      accessibilityRole="alert"
      pointerEvents={action ? "box-none" : "none"}
      style={[
        styles.floating,
        isProminent && styles.floatingProminent,
        bottom !== undefined && { bottom },
        style,
      ]}
    >
      {tone === FLOATING_NOTICE_TONES.ATTENTION ? (
        <Icon color={colors.palette.yellow[500]} name="alert-triangle" size={18} />
      ) : (
        <Icon
          color={isProminent ? colors.tasks.noticeCheck : colors.palette.green[500]}
          name="check-circle"
          size={isProminent ? 20 : 18}
        />
      )}
      <Text style={[styles.floatingText, isProminent && styles.floatingTextProminent]}>
        {message}
      </Text>
      {action ? (
        <Pressable
          accessibilityLabel={action.label}
          accessibilityRole="button"
          hitSlop={12}
          onPress={action.onPress}
          style={({ pressed }) => pressed && styles.pressed}
        >
          <Text style={styles.floatingAction}>{action.label}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

/** Etiqueta do tipo, à direita, ao lado da hora: "Canal", "Grupo" (CHAT 22.01). */
export function TypeBadge({ label }) {
  if (!label) return null;

  return (
    <View style={[styles.badge, label === "Grupo" ? styles.badgeNeutral : styles.badgeBrand]}>
      <Text style={[styles.badgeText, label === "Grupo" ? styles.badgeTextNeutral : styles.badgeTextBrand]}>
        {label}
      </Text>
    </View>
  );
}

/**
 * Etiqueta de papel na lista de participantes: "Dono" no grupo e no canal
 * manual (CHAT 22.11 e 22.13, DEC-026 q4), "Publica" e "Só lê".
 */
export const ROLE_TAG_TONES = Object.freeze({
  OWNER: "owner",
  PUBLISHES: "publishes",
  READS: "reads",
});

const ROLE_TAG_STYLES = Object.freeze({
  [ROLE_TAG_TONES.OWNER]: {
    background: colors.palette.yellow[50],
    text: colors.palette.yellow[800],
  },
  [ROLE_TAG_TONES.PUBLISHES]: {
    background: colors.status.successBackground,
    text: colors.status.successText,
  },
  [ROLE_TAG_TONES.READS]: {
    background: colors.palette.grey[100],
    text: colors.text.secondary,
  },
});

export function RoleTag({ label, tone }) {
  const tagStyle = ROLE_TAG_STYLES[tone] ?? ROLE_TAG_STYLES[ROLE_TAG_TONES.READS];

  return (
    <View style={[styles.roleTag, { backgroundColor: tagStyle.background }]}>
      <Text style={[styles.roleTagText, { color: tagStyle.text }]}>{label}</Text>
    </View>
  );
}

/**
 * Linhas em esqueleto dentro do cartão de uma lista, abaixo das linhas que já
 * chegaram (CHAT 22.02). O texto do carregamento fica em `ListLoadingCaption`,
 * abaixo do cartão.
 *
 * @param {number} [avatarSize] tamanho do círculo, o mesmo do avatar das linhas: 48 nas
 *   conversas e 40 nas mensagens de uma categoria.
 */
export function SkeletonRows({ count = 3, avatarSize = 48 }) {
  const avatar = { width: avatarSize, height: avatarSize, borderRadius: avatarSize / 2 };

  return Array.from({ length: count }, (_, index) => (
    <View
      importantForAccessibility="no-hide-descendants"
      key={`skeleton-${index}`}
      style={[styles.skeletonRow, index < count - 1 && rowDivider]}
      testID="skeleton-row"
    >
      <View style={[styles.skeletonAvatar, avatar]} />
      <View style={styles.skeletonTexts}>
        <View style={styles.skeletonLineStrong} />
        <View style={styles.skeletonLineSoft} />
      </View>
    </View>
  ));
}

/**
 * Texto do carregamento abaixo do cartão: "Carregando conversas…" (CHAT 22.02).
 */
export function ListLoadingCaption({ label }) {
  return (
    <Text
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.caption}
    >
      {label}
    </Text>
  );
}

/** Marca de seleção: caixa quadrada (vários) ou botão de opção (um só). */
export function SelectionMark({ checked, single = false, disabled = false }) {
  if (single) {
    return (
      <View style={[styles.radio, checked && styles.radioChecked, disabled && styles.markDisabled]}>
        {checked ? <View style={styles.radioDot} /> : null}
      </View>
    );
  }

  return (
    <View style={[styles.box, checked && styles.boxChecked, disabled && styles.markDisabled]}>
      {checked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
    </View>
  );
}

/**
 * Interruptor de liga e desliga com o rótulo embaixo, como "Pode publicar" e
 * "Só lê" na criação do canal (CHAT 22.09).
 */
export function PublishSwitch({ value, onChange, disabled = false, accessibilityLabel }) {
  return (
    <Pressable
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="switch"
      accessibilityState={{ checked: value, disabled }}
      disabled={disabled}
      hitSlop={8}
      onPress={() => onChange?.(!value)}
      style={styles.switchWrap}
    >
      <View style={[styles.switchTrack, value && styles.switchTrackOn, disabled && styles.markDisabled]}>
        <View style={[styles.switchThumb, value && styles.switchThumbOn]} />
      </View>
      <Text style={styles.switchLabel}>{value ? "Pode publicar" : "Só lê"}</Text>
    </Pressable>
  );
}

/**
 * Opção em linha com ícone, título e apoio, como "Novo grupo" e "Sair do
 * grupo" (CHAT 22.04 e 22.11). `danger` pinta de vermelho.
 */
export function OptionRow({ icon, title, description, onPress, danger = false, chevron = true, disabled = false, accessibilityHint }) {
  const tint = danger ? colors.palette.red[700] : colors.brand.primary;

  return (
    <Pressable
      accessibilityHint={accessibilityHint}
      accessibilityLabel={[title, description].filter(Boolean).join(", ")}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled || !onPress}
      onPress={onPress}
      style={({ pressed }) => [styles.option, pressed && styles.pressed, disabled && styles.markDisabled]}
    >
      <Icon color={tint} name={icon} size={20} />
      <View style={styles.optionTexts}>
        <Text style={[styles.optionTitle, danger && { color: tint }]}>{title}</Text>
        {description ? <Text style={styles.optionDescription}>{description}</Text> : null}
      </View>
      {chevron && onPress ? <Icon color={colors.palette.grey[400]} name="chevron-right" size={20} /> : null}
    </Pressable>
  );
}

/** Pílula do participante escolhido, com o "x" que o retira (CHAT 22.07). */
export function SelectedChip({ label, onRemove }) {
  return (
    <View style={[styles.selectedChip, !onRemove && styles.selectedChipFixed]}>
      <Text numberOfLines={1} style={styles.selectedChipText}>
        {label}
      </Text>
      {onRemove ? (
        <Pressable
          accessibilityLabel={`Retirar ${label}`}
          accessibilityRole="button"
          hitSlop={6}
          onPress={onRemove}
          style={styles.selectedChipRemove}
        >
          <Icon color={colors.text.onBrand} name="x" size={20} />
        </Pressable>
      ) : null}
    </View>
  );
}

/** Divisória entre as linhas dentro do `ListCard`. */
export const rowDivider = {
  borderBottomWidth: 1,
  borderBottomColor: colors.border.subtle,
};

// Rótulos, legendas e linhas de apoio dos frames do Chat; não está nas escalas do tema.
const DETAIL_TEXT = { fontSize: 13, lineHeight: 19 };

const styles = StyleSheet.create({
  listCard: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
    overflow: "hidden",
  },
  // Com a letra grande do sistema, o texto da direita desce inteiro para a linha de baixo.
  sectionRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  sectionLabel: {
    ...DETAIL_TEXT,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.text.secondary,
  },
  caption: {
    ...DETAIL_TEXT,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  // Maior que a área do gesto ou dos botões do sistema; o que sobra fica fora da tela.
  // Pelo `bottom`, e não por `top: "100%"`, que o React Native calcula sem o recuo da
  // barra: o branco cobriria a ponta do botão.
  actionBarFill: {
    position: "absolute",
    right: 0,
    bottom: -64,
    left: 0,
    height: 64,
    backgroundColor: colors.surface.default,
  },
  actionBarContent: { width: "100%", maxWidth: 720, alignSelf: "center", gap: 8 },
  actionButton: { borderRadius: 12 },
  actionBarNote: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
    textAlign: "center",
  },
  offlineBanner: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[600],
  },
  offlineTexts: { flex: 1, gap: 6 },
  offlineText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.onBrand,
  },
  offlineAction: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  infoNote: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 14,
    borderRadius: 12,
    backgroundColor: colors.status.infoBackground,
  },
  infoText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flex: 1,
    color: colors.brand.deep,
  },
  floating: {
    position: "absolute",
    left: 16,
    right: 16,
    bottom: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.text.input,
  },
  floatingText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flex: 1,
    color: colors.text.onBrand,
  },
  floatingProminent: {
    paddingHorizontal: 14,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.18,
    shadowRadius: 16,
    elevation: 6,
  },
  floatingTextProminent: { ...typography.p },
  floatingAction: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.tasks.noticeAction,
  },
  badge: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 6, borderWidth: 1 },
  badgeBrand: { backgroundColor: colors.surface.tint, borderColor: colors.border.lavenderStrong },
  badgeNeutral: { backgroundColor: colors.palette.grey[100], borderColor: colors.border.default },
  badgeText: { ...typography.small, ...fontVariants.inter.semiBold, fontSize: 11 },
  badgeTextBrand: { color: colors.brand.primary },
  badgeTextNeutral: { color: colors.text.secondary },
  skeletonRow: { minHeight: 72, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  skeletonAvatar: { backgroundColor: colors.wireframe.skeletonStrong },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonLineStrong: {
    width: "60%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonLineSoft: {
    width: "85%",
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.wireframe.skeletonSoft,
  },
  // Pílula sem borda (CHAT 22.11 e 22.13).
  roleTag: { paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  roleTagText: { ...typography.small, ...fontVariants.inter.semiBold, fontSize: 11 },
  box: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    backgroundColor: colors.surface.default,
  },
  boxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
  },
  radioChecked: { borderColor: colors.brand.primary },
  radioDot: { width: 12, height: 12, borderRadius: 6, backgroundColor: colors.brand.primary },
  markDisabled: { opacity: 0.45 },
  // Alinhado à direita (CHAT 22.09): o switch não se desloca quando o rótulo
  // troca entre "Pode publicar" e "Só lê", que têm larguras diferentes.
  switchWrap: { alignItems: "flex-end", gap: 4 },
  switchTrack: {
    width: 46,
    height: 28,
    padding: 3,
    borderRadius: 14,
    backgroundColor: colors.palette.grey[300],
  },
  switchTrackOn: { backgroundColor: colors.brand.primary },
  switchThumb: { width: 22, height: 22, borderRadius: 11, backgroundColor: colors.surface.default },
  switchThumbOn: { alignSelf: "flex-end" },
  switchLabel: { ...typography.small, ...fontVariants.inter.medium, fontSize: 11, color: colors.text.secondary },
  selectedChip: {
    maxWidth: "100%",
    flexDirection: "row",
    alignItems: "center",
    minHeight: 45,
    paddingLeft: 12,
    paddingRight: 6,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.brand.primary,
  },
  selectedChipFixed: { paddingRight: 12 },
  selectedChipText: { ...DETAIL_TEXT, ...fontVariants.inter.medium, flexShrink: 1, color: colors.text.onBrand },
  selectedChipRemove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  option: {
    paddingHorizontal: 4,
    paddingVertical: 13,
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
  },
  optionTexts: { flex: 1, minWidth: 0, gap: 2 },
  optionTitle: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  optionDescription: { ...DETAIL_TEXT, ...fontVariants.inter.regular, color: colors.palette.grey[500] },
  pressed: { opacity: 0.72 },
});
