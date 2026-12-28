import { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import SearchField from "@/components/ui/SearchField";
import { formatLoadMoreLabel } from "@/features/properties/property-list-pages";
import { colors, fontVariants } from "@/theme";

// Peças que se repetem nas duas etapas da transferência de colaboradores (PROP
// 18.01 a 18.17, 18.25 e 18.26).

// Limite de `search` no contrato.
const SEARCH_MAX_LENGTH = 100;

/** Busca com a moldura roxa enquanto tem foco ou texto (PROP 18.03). */
export function TransferSearchField({ list, placeholder }) {
  const [isFocused, setIsFocused] = useState(false);

  return (
    <View style={styles.searchRow}>
      <SearchField
        maxLength={SEARCH_MAX_LENGTH}
        onBlur={() => setIsFocused(false)}
        onChangeText={list.setSearch}
        onClear={list.clearSearch}
        onFocus={() => setIsFocused(true)}
        placeholder={placeholder}
        style={[styles.search, (isFocused || list.search) && styles.searchActive]}
        value={list.search}
        variant="frame"
      />
    </View>
  );
}

/** Marca da linha: caixa para vários colaboradores, círculo para um destino. */
export function TransferMark({ checked, single = false }) {
  if (single) {
    return (
      <View style={[styles.mark, styles.radio, checked && styles.markActive]}>
        {checked ? <View style={styles.radioDot} /> : null}
      </View>
    );
  }

  return (
    <View style={[styles.mark, styles.box, checked && styles.boxChecked]}>
      {checked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
    </View>
  );
}

/** A contagem e "Mostrar mais" abaixo da lista. */
export function TransferListFooter({ list, summary, failureMessage }) {
  return (
    <View style={styles.footer}>
      {list.loadMoreFailed ? <InlineNotice message={failureMessage} tone={NOTICE_TONES.ERROR} /> : null}
      <Text style={styles.summary}>{summary}</Text>
      {list.hasMore ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={formatLoadMoreLabel(list.page, list.totalItems)}
          loading={list.isLoadingMore}
          onPress={list.loadMore}
          size={BUTTON_SIZES.LARGE}
          style={styles.loadMore}
          textStyle={styles.actionText}
        />
      ) : null}
    </View>
  );
}

/**
 * Barra fixa do rodapé: a volta à esquerda e "Transferir (N)". Desabilitado, o
 * botão fica cinza, como no PROP 18.04.
 */
export function TransferActionBar({ backLabel, onBack, label, onPress, disabled }) {
  return (
    <View style={styles.bar}>
      <View style={styles.barContent}>
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label={backLabel}
          onPress={onBack}
          size={BUTTON_SIZES.LARGE}
          style={styles.back}
          textStyle={styles.actionText}
        />
        <Button
          disabled={disabled}
          label={label}
          onPress={onPress}
          size={BUTTON_SIZES.LARGE}
          style={[styles.transfer, disabled && styles.transferDisabled]}
          textStyle={[styles.actionText, disabled && styles.transferDisabledText]}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  searchRow: { flexDirection: "row" },
  search: { flex: 1, borderRadius: 12 },
  searchActive: { borderWidth: 2, borderColor: colors.brand.primary },
  mark: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    backgroundColor: colors.surface.default,
  },
  markActive: { borderColor: colors.brand.primary },
  box: { borderRadius: 6 },
  boxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  radio: { borderRadius: 11 },
  radioDot: { width: 12, height: 12, borderRadius: 6, backgroundColor: colors.brand.primary },
  footer: { gap: 10 },
  summary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  loadMore: { borderRadius: 12, borderWidth: 1.5 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 23 },
  bar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  barContent: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  back: { alignSelf: "center", paddingHorizontal: 12 },
  transfer: { flex: 1, borderRadius: 12 },
  transferDisabled: {
    opacity: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[200],
  },
  transferDisabledText: { color: colors.palette.grey[400] },
});
