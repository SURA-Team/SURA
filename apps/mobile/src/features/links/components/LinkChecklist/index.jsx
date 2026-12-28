import { Pressable, StyleSheet, Text, View } from "react-native";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import LinkSection from "@/features/links/components/LinkSection";
import { SELECTION_BADGES, formatSelectionCounter } from "@/features/links/link-messages";
import { colors, fontVariants, typography } from "@/theme";

// Cores dos selos das seleções (FR-021; VINC 08.07, 08.13 e 08.31).
const BADGE_STYLES = Object.freeze({
  added: { background: colors.palette.primary[50], color: colors.brand.primary },
  removed: {
    background: colors.wireframe.badgePendingSurface,
    color: colors.wireframe.badgePendingText,
  },
  created: { background: colors.status.successBackground, color: colors.status.successText },
});

function SelectionBadge({ kind }) {
  const tone = BADGE_STYLES[kind];
  if (!tone) return null;

  return (
    <View style={[styles.badge, { backgroundColor: tone.background }]}>
      <Text style={[styles.badgeText, { color: tone.color }]}>{SELECTION_BADGES[kind]}</Text>
    </View>
  );
}

/**
 * Uma linha de seleção. Na seleção múltipla, segue os VINC 08.06 e 08.29:
 * nome (em destaque quando marcado), selos, a linha secundária
 * `item.description` e a caixa à direita, com um traço entre as linhas.
 * `badges` traz as chaves de `SELECTION_BADGES` do item.
 */
export function ChecklistOption({ item, checked, disabled, single, onToggle, badges = [], divider }) {
  const badgeLabels = badges.map((kind) => SELECTION_BADGES[kind]).filter(Boolean);
  const accessibilityLabel = [item.name, ...badgeLabels].join(", ");

  if (single) {
    return (
      <Pressable
        accessibilityLabel={item.name}
        accessibilityRole="radio"
        accessibilityState={{ checked, disabled }}
        disabled={disabled}
        onPress={() => onToggle(item.id)}
        style={({ pressed }) => [styles.option, pressed && !disabled && styles.pressed]}
      >
        <View style={[styles.radio, disabled && styles.boxDisabled]}>
          {checked ? <View style={styles.radioDot} /> : null}
        </View>
        <Text style={[styles.optionText, disabled && styles.optionTextDisabled]}>{item.name}</Text>
      </Pressable>
    );
  }

  return (
    <Pressable
      accessibilityHint={item.description || undefined}
      accessibilityLabel={accessibilityLabel}
      accessibilityRole="checkbox"
      accessibilityState={{ checked, disabled }}
      disabled={disabled}
      onPress={() => onToggle(item.id)}
      style={({ pressed }) => [
        styles.row,
        divider && styles.rowDivider,
        pressed && !disabled && styles.pressed,
      ]}
    >
      <View style={styles.rowTexts}>
        <View style={styles.rowTitleLine}>
          <Text style={[styles.rowText, checked && styles.rowTextChecked]}>{item.name}</Text>
          {badges.map((kind) => (
            <SelectionBadge key={kind} kind={kind} />
          ))}
        </View>
        {item.description ? <Text style={styles.rowDescription}>{item.description}</Text> : null}
      </View>
      <View
        style={[
          styles.box,
          checked && styles.boxChecked,
          disabled && (checked ? styles.boxCheckedDisabled : styles.boxDisabled),
        ]}
      >
        {checked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
      </View>
    </Pressable>
  );
}

/**
 * "+ Adicionar setor" ou "+ Adicionar cargo" no fim da lista do bloco, como
 * botão de texto (VINC 08.06 e 08.29; D5 da SPEC-008).
 */
export function ChecklistAddLink({ label, onPress }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.addLink, pressed && styles.pressed]}
    >
      <Text style={styles.addLinkText}>{`+ ${label}`}</Text>
    </Pressable>
  );
}

/**
 * Bloco de seleção de Vínculos (VINC 08.06, 08.29 e o bloco de perfis): título,
 * descrição, o contador "<n> de <total> selecionados" e uma linha por item. Sem
 * permissão de edição, as caixas ficam desabilitadas (seção 4 da
 * especificação).
 *
 * @param {{ id: string, name: string, description?: string }[]} choices itens
 *   oferecidos; `description` é a linha secundária, como os tipos de
 *   propriedade do setor (VINC 08.06).
 * @param {string[]} selectedIds itens marcados.
 * @param {Record<string, string[]>} [badges] selos por item, de
 *   `selectionBadges` (FR-021 da SPEC-008).
 * @param {React.ReactNode} [headerRight] ação no cabeçalho do bloco.
 * @param {React.ReactNode} [footer] mostrado depois das linhas, como o
 *   "+ Adicionar setor" dos VINC 08.06 e 08.29 (D5 da SPEC-008).
 * @param {() => void} [onClear] mostra "Limpar seleção" ao lado do contador,
 *   desabilitado com 0 marcados ou com `disabled` (FR-005 da SPEC-008; DEC-033
 *   q2). A tela só o passa a quem pode editar.
 * @param {boolean} [single] escolha de um só item, com botões de opção e sem o
 *   contador, como os perfis do cargo.
 * @param {React.ReactNode} [children] avisos do bloco, acima das caixas.
 */
export default function LinkChecklist({
  title,
  description,
  choices,
  selectedIds,
  onToggle,
  disabled = false,
  single = false,
  error,
  badges = {},
  headerRight,
  footer,
  onClear,
  children,
}) {
  const counter = (
    <Text accessibilityLiveRegion="polite" style={styles.counter}>
      {formatSelectionCounter(selectedIds.length, choices.length)}
    </Text>
  );

  return (
    <LinkSection description={description} headerRight={headerRight} title={title}>
      {children}
      {single ? null : onClear ? (
        <View style={styles.counterRow}>
          {counter}
          <Pressable
            accessibilityRole="button"
            accessibilityState={{ disabled: disabled || selectedIds.length === 0 }}
            disabled={disabled || selectedIds.length === 0}
            hitSlop={13}
            onPress={onClear}
          >
            <Text
              style={[
                styles.clearText,
                (disabled || selectedIds.length === 0) && styles.clearTextDisabled,
              ]}
            >
              Limpar seleção
            </Text>
          </Pressable>
        </View>
      ) : (
        counter
      )}
      {error ? <FieldError message={error} /> : null}
      <View
        accessibilityLabel={title}
        accessibilityRole={single ? "radiogroup" : "list"}
        style={single ? styles.options : null}
      >
        {choices.map((item, index) => (
          <ChecklistOption
            badges={badges[item.id]}
            checked={selectedIds.includes(item.id)}
            disabled={disabled}
            divider={index > 0}
            item={item}
            key={item.id}
            onToggle={onToggle}
            single={single}
          />
        ))}
      </View>
      {footer}
    </LinkSection>
  );
}

const styles = StyleSheet.create({
  // "4 de 6 selecionados": 13 px, seminegrito, roxo escuro (VINC 08.06 e 08.29).
  counter: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
  },
  counterRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  // Os dois links de texto têm 44 de toque, como a "Área de toque 44" do VINC 08.06:
  // este, pelo respiro que a margem desconta, porque o navegador ignora o `hitSlop`;
  // "Limpar seleção", pelo `hitSlop`.
  addLink: { alignSelf: "flex-start", paddingVertical: 12, marginVertical: -12 },
  addLinkText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  clearText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  clearTextDisabled: { color: colors.palette.grey[400] },
  options: { gap: 10 },
  // Linha da seleção múltipla (VINC 08.06): traço entre as linhas, caixa à
  // direita.
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 12,
  },
  rowDivider: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  rowTexts: { flex: 1, gap: 2 },
  rowTitleLine: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 },
  rowText: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  rowTextChecked: { ...fontVariants.inter.semiBold },
  rowDescription: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  badge: { borderRadius: 999, paddingHorizontal: 8, paddingVertical: 2 },
  badgeText: { ...fontVariants.inter.semiBold, fontSize: 11, lineHeight: 16 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.brand.primary, borderColor: colors.brand.primary },
  boxCheckedDisabled: { opacity: 0.45 },
  radio: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  radioDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.brand.primary,
  },
  boxDisabled: { opacity: 0.5 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.primary,
  },
  optionTextDisabled: { color: colors.palette.grey[800] },
});
