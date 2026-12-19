import { useEffect, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_APPEARANCES, ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineSelect from "@/components/ui/InlineSelect";
import TextField, { FieldLabel, fieldStyles } from "@/components/ui/TextField";
import OfflineRetryBanner from "@/features/users/components/OfflineRetryBanner";
import OptionsLoadingField from "@/features/users/components/OptionsLoadingField";
import UserActionButton from "@/features/users/components/UserActionButton";
import { maskDate } from "@/features/users/invitation-form-model";
import {
  OPTIONS_STATE,
  OPTIONS_TEXTS,
  isOptionsBlocked,
} from "@/features/users/structure-options-state";
import { changeFilterOption, narrowFilterOptions } from "@/features/users/user-filter-options";
import {
  EMPTY_USER_FILTERS,
  INVALID_PERIOD_MESSAGE,
  formatClearFiltersLabel,
  formatPreviewLabel,
  toServiceFilters,
} from "@/features/users/user-list-model";
import { STATUS_FILTER_OPTIONS } from "@/features/users/user-presentation";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { colors, fontVariants } from "@/theme";

const SELECT_FIELDS = [
  ["propertyId", "Propriedade", "Todas as propriedades", "properties"],
  ["sectorId", "Setor", "Todos os setores", "sectors"],
  ["jobTitleId", "Cargo", "Todos os cargos", "jobTitles"],
];

const DATE_FIELDS = [
  ["createdFrom", "De"],
  ["createdTo", "Até"],
];

const NO_PREVIEW = Object.freeze({ key: null, total: null });

const isNull = (value) => value === null;

/**
 * Campo sem lista enquanto as opções não chegaram: esmaecido, com a seta e sem
 * cadeado (USR 19.01, 19.03 e 19.04), porque não é uma trava da permissão.
 */
function DisabledSelect({ label, text }) {
  return (
    <View style={styles.field}>
      <FieldLabel label={label} style={styles.label} />
      <View
        accessibilityLabel={`${label}: ${text}`}
        accessibilityState={{ disabled: true }}
        accessible
        style={[fieldStyles.input, fieldStyles.locked, styles.select, styles.dimmed]}
      >
        <Text numberOfLines={1} style={[styles.selectText, styles.dimmedText]}>
          {text}
        </Text>
        <Icon color={colors.palette.grey[500]} name="chevron-down" size={24} />
      </View>
    </View>
  );
}

function StatusChips({ value, onChange }) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>Situação</Text>
      <View accessibilityLabel="Situação" accessibilityRole="radiogroup" style={styles.chips}>
        {STATUS_FILTER_OPTIONS.map((option) => {
          const selected = option.key === value;

          return (
            <Pressable
              accessibilityRole="radio"
              accessibilityState={{ checked: selected }}
              key={option.key}
              onPress={() => onChange(option.key)}
              style={({ pressed }) => [
                styles.chip,
                selected && styles.chipSelected,
                pressed && styles.pressed,
              ]}
            >
              {selected ? <Icon color={colors.brand.primary} name="check" size={16} /> : null}
              <Text style={[styles.chipText, selected && styles.chipTextSelected]}>
                {option.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

/**
 * "Filtrar usuários" (USR 15.06 a 15.08): situação, propriedade, setor, cargo e
 * período de cadastro. A folha guarda o rascunho, que começa nos filtros
 * aplicados a cada abertura; a lista só muda em `onApply`. Fechar descarta.
 *
 * "Ver N usuários" mostra quantos a lista terá, contados depois de uma pausa na
 * edição. Com o período inválido, nada é consultado nem aplicado.
 *
 * @param {object} applied filtros aplicados, no formato de `EMPTY_USER_FILTERS`.
 * @param {{ properties, sectors, jobTitles, tree? }} [options] opções de
 *   `getUserFilterOptions` (SPEC-019), já no escopo de leitura.
 * @param {string} [optionsState] `OPTIONS_STATE` dessas opções: carregando
 *   (USR 19.01), prontas (USR 19.02), com erro (USR 19.03) ou sem internet
 *   (USR 19.04). Sem permissão (403), os campos de propriedade, setor e cargo
 *   não aparecem; o estado desenhado está pendente com a UX/UI (DEC-114 q8).
 * @param {() => void} [onRetryOptions] "Tentar novamente" do USR 19.03 e 19.04.
 * @param {(filters: object) => Promise<number>} countUsers total com os filtros
 *   do `listUsers`; memorizado com `useCallback`.
 */
export default function UserFilterPanel({
  visible,
  applied,
  options,
  optionsState = OPTIONS_STATE.READY,
  onRetryOptions,
  countUsers,
  onApply,
  onClose,
}) {
  const [wasVisible, setWasVisible] = useState(false);
  const [draft, setDraft] = useState(applied);
  const [openSelect, setOpenSelect] = useState(null);
  // A data incompleta só é recusada ao aplicar, para o erro não aparecer a cada
  // dígito.
  const [hasSubmitted, setHasSubmitted] = useState(false);
  const [preview, setPreview] = useState(NO_PREVIEW);

  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setDraft(applied);
      setOpenSelect(null);
      setHasSubmitted(false);
      setPreview(NO_PREVIEW);
    }
  }

  const { filters, error, fields = [] } = toServiceFilters(draft);
  const shownError = error === INVALID_PERIOD_MESSAGE || hasSubmitted ? error : undefined;

  const previewKey = visible && filters ? JSON.stringify(filters) : null;
  const countedKey = useDebouncedValue(previewKey, undefined, { isImmediate: isNull });

  useEffect(() => {
    if (countedKey === null) return undefined;

    let isCurrent = true;
    const show = (total) => {
      if (isCurrent) setPreview({ key: countedKey, total });
    };
    countUsers(JSON.parse(countedKey)).then(show, () => show(null));

    return () => {
      isCurrent = false;
    };
  }, [countUsers, countedKey]);

  // Com o período inválido, o botão mantém o último total (USR 15.08).
  const total = previewKey === null || preview.key === previewKey ? preview.total : null;

  function change(key, value) {
    setDraft((current) => changeFilterOption(options, current, key, value));
    setHasSubmitted(false);
  }

  function clear() {
    setDraft(EMPTY_USER_FILTERS);
    setOpenSelect(null);
    setHasSubmitted(false);
  }

  function apply() {
    if (error) setHasSubmitted(true);
    else onApply(draft);
  }

  function renderSelectFields() {
    if (optionsState === OPTIONS_STATE.FORBIDDEN) return null;

    if (!options || optionsState !== OPTIONS_STATE.READY) {
      const isLoading = !isOptionsBlocked(optionsState);

      return SELECT_FIELDS.map(([key, label, allLabel]) =>
        isLoading && key === "propertyId" ? (
          <OptionsLoadingField key={key} label={label} rows={3} showsMessage />
        ) : (
          <DisabledSelect
            key={key}
            label={label}
            text={isLoading ? allLabel : OPTIONS_TEXTS.unavailableValue}
          />
        ),
      );
    }

    const narrowed = narrowFilterOptions(options, draft);

    return SELECT_FIELDS.map(([key, label, allLabel, optionsKey]) => (
      <InlineSelect
        hint={narrowed.hints[optionsKey]}
        isOpen={openSelect === key}
        key={key}
        label={label}
        labelStyle={styles.label}
        onChange={(value) => change(key, value)}
        onOpenChange={(isOpen) => setOpenSelect(isOpen ? key : null)}
        options={[
          { label: allLabel, value: "" },
          ...narrowed[optionsKey].map(({ id, name }) => ({ label: name, value: id })),
        ]}
        placeholder={allLabel}
        selectStyle={styles.select}
        textStyle={styles.selectText}
        value={draft[key]}
      />
    ));
  }

  return (
    <BottomSheet
      footer={
        <>
          <UserActionButton label={formatPreviewLabel(total)} onPress={apply} primary />
          <Pressable
            accessibilityRole="button"
            onPress={clear}
            style={({ pressed }) => [styles.clear, pressed && styles.pressed]}
          >
            <Text style={styles.clearText}>{formatClearFiltersLabel(draft)}</Text>
          </Pressable>
        </>
      }
      onClose={onClose}
      title="Filtrar usuários"
      visible={visible}
    >
      <StatusChips onChange={(key) => change("statusKey", key)} value={draft.statusKey} />

      {/* O aviso fica entre a situação e os campos que ele afeta (USR 19.03 e 19.04). */}
      {optionsState === OPTIONS_STATE.OFFLINE ? (
        <OfflineRetryBanner message={OPTIONS_TEXTS.filter.offline} onRetry={onRetryOptions} />
      ) : optionsState === OPTIONS_STATE.UNAVAILABLE ? (
        <InlineAlert
          action={{ label: "Tentar novamente", onPress: onRetryOptions }}
          appearance={ALERT_APPEARANCES.USERS}
          title={OPTIONS_TEXTS.filter.unavailable}
          tone={ALERT_TONES.DANGER}
        />
      ) : null}

      {renderSelectFields()}

      <View style={styles.period}>
        <View style={styles.dates}>
          {DATE_FIELDS.map(([key, label]) => {
            const isInvalid = Boolean(shownError) && fields.includes(key);

            // O erro é um só, abaixo das duas datas (USR 15.08).
            return (
              <TextField
                accessibilityHint={isInvalid ? shownError : undefined}
                accessibilityLabel={`Data de cadastro, ${label.toLowerCase()}`}
                inputStyle={[styles.dateInput, isInvalid && styles.dateInputInvalid]}
                key={key}
                keyboardType="number-pad"
                label={label}
                labelStyle={styles.label}
                maxLength={10}
                onChangeText={(text) => change(key, maskDate(text))}
                placeholder="dd/mm/aaaa"
                style={styles.date}
                value={draft[key]}
              />
            );
          })}
        </View>
        {shownError ? (
          <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.error}>
            <Icon color={colors.wireframe.alertErrorText} name="alert-circle" size={16} />
            <Text style={styles.errorText}>{shownError}</Text>
          </View>
        ) : null}
      </View>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  field: { gap: 6 },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    textTransform: "uppercase",
    color: colors.palette.grey[600],
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    minHeight: 44,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  chipSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  chipTextSelected: { color: colors.brand.primary },
  select: { minHeight: 50, paddingHorizontal: 14, borderWidth: 1 },
  selectText: {
    fontSize: 16,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  period: { gap: 6 },
  dates: { flexDirection: "row", gap: 10 },
  date: { flex: 1, minWidth: 0 },
  dateInput: { height: 50, borderRadius: 12, fontSize: 16, color: colors.palette.grey[900] },
  // A borda cresce para dentro: o texto não se move.
  dateInputInvalid: {
    paddingHorizontal: 13,
    borderWidth: 2,
    borderColor: colors.wireframe.alertErrorText,
  },
  error: { flexDirection: "row", alignItems: "center", gap: 6 },
  errorText: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.alertErrorText,
  },
  clear: { height: 48, alignItems: "center", justifyContent: "center" },
  clearText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  dimmed: { opacity: 0.6, flexDirection: "row", alignItems: "center", gap: 12 },
  dimmedText: { flex: 1, color: colors.palette.grey[500] },
  pressed: { opacity: 0.72 },
});
