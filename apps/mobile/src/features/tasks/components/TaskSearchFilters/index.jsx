import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import { maskDate, toContractDate } from "@/features/tasks/task-form-model";
import {
  TASK_SEARCH_DUE_OPTIONS,
  TASK_SEARCH_STATUS_OPTIONS,
} from "@/features/tasks/search/task-search-presentation";
import { emptyTaskSearchFilters } from "@/features/tasks/search/task-search-model";
import { colors, fontVariants } from "@/theme";

// Textos do TAR 39.07. Os marcados com PENDENTE não estão no frame e ficam para
// a UX/UI confirmar (conferência da T029).
export const TASK_SEARCH_FILTERS_TEXTS = Object.freeze({
  title: "Filtros",
  status: "STATUS",
  assignee: "RESPONSÁVEL",
  // PENDENTE (UX/UI): o responsável ainda não escolhido.
  anyAssignee: "Todas as pessoas",
  due: "PRAZO",
  from: "De",
  to: "Até",
  hint: "Escolha uma opção rápida ou um período de datas.",
  apply: "Aplicar filtros",
  clear: "Limpar filtros",
  // PENDENTE (UX/UI): os erros do período não estão no frame.
  invalidDate: "Digite a data no formato DD/MM/AAAA.",
  invertedPeriod: "A data final não pode ser antes da inicial.",
});

/** O rascunho dos filtros a partir dos aplicados: o período volta a `DD/MM/AAAA`. */
export function draftOfFilters(filters) {
  const toText = (isoDate) => (isoDate ? isoDate.split("-").reverse().join("/") : "");

  return {
    status: [...filters.status],
    assignee: filters.assignee,
    due: filters.due,
    dueFromText: toText(filters.dueFrom),
    dueToText: toText(filters.dueTo),
  };
}

/**
 * Os erros do período do rascunho: data incompleta ou inexistente, e o fim antes
 * do começo. `{}` quando o período pode ser aplicado.
 */
export function periodErrorsOf(draft) {
  const errors = {};
  const from = draft.dueFromText ? toContractDate(draft.dueFromText) : null;
  const to = draft.dueToText ? toContractDate(draft.dueToText) : null;
  if (draft.dueFromText && !from) errors.dueFrom = TASK_SEARCH_FILTERS_TEXTS.invalidDate;
  if (draft.dueToText && !to) errors.dueTo = TASK_SEARCH_FILTERS_TEXTS.invalidDate;
  if (from && to && to < from) errors.dueTo = TASK_SEARCH_FILTERS_TEXTS.invertedPeriod;

  return errors;
}

/** Os filtros aplicados a partir do rascunho já conferido. */
export function filtersOfDraft(draft) {
  return {
    ...emptyTaskSearchFilters(),
    status: [...draft.status],
    assignee: draft.assignee,
    due: draft.due,
    dueFrom: draft.dueFromText ? toContractDate(draft.dueFromText) : null,
    dueTo: draft.dueToText ? toContractDate(draft.dueToText) : null,
  };
}

function SectionTitle({ children }) {
  return <Text style={styles.section}>{children}</Text>;
}

function Option({ label, selected, onPress }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="checkbox"
      accessibilityState={{ checked: selected }}
      onPress={onPress}
      style={({ pressed }) => [
        styles.option,
        selected && styles.optionSelected,
        pressed && styles.pressed,
      ]}
    >
      {selected ? <Icon color={colors.brand.primary} name="check-thin" size={16} /> : null}
      <Text style={[styles.optionText, selected && styles.optionTextSelected]}>{label}</Text>
    </Pressable>
  );
}

function DateInput({ placeholder, accessibilityLabel, value, problem, onChangeText }) {
  // O erro aparece uma vez, abaixo do par "De" e "Até"; o campo só o anuncia. O leitor
  // de tela do celular não lê `invalid`, só a dica.
  return (
    <TextField
      accessibilityHint={problem}
      accessibilityState={{ invalid: Boolean(problem) }}
      appearance={FIELD_APPEARANCES.FRAME}
      hideLabel
      highlightOnFocus
      icon="calendar"
      keyboardType="number-pad"
      label={accessibilityLabel}
      maxLength={10}
      onChangeText={(text) => onChangeText(maskDate(text))}
      placeholder={placeholder}
      style={styles.dateEntry}
      value={value}
    />
  );
}

/**
 * Folha "Filtros" da busca (SPEC-039, história 3; TAR 39.07): status, que
 * somam; o responsável, escolhido numa tela própria (TAR 39.08); e o prazo,
 * por uma opção rápida ou por um período de datas, nunca os dois.
 *
 * O rascunho (`draft`, de `draftOfFilters`) fica com quem usa, para sobreviver à
 * ida à escolha do responsável. "Aplicar filtros" entrega os filtros conferidos;
 * "Limpar filtros" tira todos e aplica na hora.
 */
export default function TaskSearchFilters({
  visible,
  draft,
  onChangeDraft,
  onApply,
  onClear,
  onPickAssignee,
  onClose,
}) {
  const texts = TASK_SEARCH_FILTERS_TEXTS;
  const errors = periodErrorsOf(draft);
  const hasErrors = Object.keys(errors).length > 0;

  function toggleStatus(value) {
    const status = draft.status.includes(value)
      ? draft.status.filter((item) => item !== value)
      : [...draft.status, value];
    onChangeDraft({ ...draft, status });
  }

  function chooseDue(value) {
    // A opção rápida tira o período, e o período tira a opção rápida.
    onChangeDraft({
      ...draft,
      due: draft.due === value ? null : value,
      dueFromText: "",
      dueToText: "",
    });
  }

  function changePeriod(field, text) {
    onChangeDraft({ ...draft, due: null, [field]: text });
  }

  return (
    <BottomSheet
      footer={
        <>
          <Button
            disabled={hasErrors}
            label={texts.apply}
            onPress={() => onApply(filtersOfDraft(draft))}
            size={BUTTON_SIZES.LARGE}
            {...taskButtonStyles({ disabled: hasErrors })}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={texts.clear}
            onPress={onClear}
            size={BUTTON_SIZES.LARGE}
            {...taskButtonStyles({ buttonStyle: BUTTON_STYLES.CLEAR })}
          />
        </>
      }
      onClose={onClose}
      title={texts.title}
      visible={visible}
    >
      <View style={styles.body}>
        <SectionTitle>{texts.status}</SectionTitle>
        <View style={styles.options}>
          {TASK_SEARCH_STATUS_OPTIONS.map((option) => (
            <Option
              key={option.value}
              label={option.label}
              onPress={() => toggleStatus(option.value)}
              selected={draft.status.includes(option.value)}
            />
          ))}
        </View>
        <SectionTitle>{texts.assignee}</SectionTitle>
        <Pressable
          accessibilityHint="Abre a escolha da pessoa"
          accessibilityLabel={`Responsável: ${draft.assignee?.name ?? texts.anyAssignee}`}
          accessibilityRole="button"
          onPress={onPickAssignee}
          style={({ pressed }) => [styles.entry, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[500]} name="user" size={20} />
          <Text
            numberOfLines={1}
            style={[styles.entryText, !draft.assignee && styles.entryPlaceholder]}
          >
            {draft.assignee?.name ?? texts.anyAssignee}
          </Text>
          <Icon color={colors.palette.grey[500]} name="chevron-right" size={20} />
        </Pressable>
        <SectionTitle>{texts.due}</SectionTitle>
        <View style={styles.options}>
          {TASK_SEARCH_DUE_OPTIONS.map((option) => (
            <Option
              key={option.value}
              label={option.label}
              onPress={() => chooseDue(option.value)}
              selected={draft.due === option.value}
            />
          ))}
        </View>
        <View style={styles.period}>
          <DateInput
            accessibilityLabel="Prazo a partir de, DD/MM/AAAA"
            problem={errors.dueFrom}
            onChangeText={(text) => changePeriod("dueFromText", text)}
            placeholder={texts.from}
            value={draft.dueFromText}
          />
          <DateInput
            accessibilityLabel="Prazo até, DD/MM/AAAA"
            problem={errors.dueTo}
            onChangeText={(text) => changePeriod("dueToText", text)}
            placeholder={texts.to}
            value={draft.dueToText}
          />
        </View>
        {hasErrors ? (
          <FieldError message={errors.dueFrom ?? errors.dueTo} />
        ) : (
          <Text style={styles.hint}>{texts.hint}</Text>
        )}
      </View>
    </BottomSheet>
  );
}

// Medidas do TAR 39.07: títulos 13/19 em cinza 600, opções de 12 em volta com
// texto 13/19, entradas de raio 12 com texto 16/23 e o apoio 13/19.
const styles = StyleSheet.create({
  body: { gap: 12 },
  section: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  options: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  option: {
    padding: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  optionSelected: { borderColor: colors.brand.primary, backgroundColor: colors.surface.tintStrong },
  optionText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  optionTextSelected: { color: colors.brand.primary },
  entry: {
    minHeight: 48,
    paddingHorizontal: 14,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  entryText: {
    ...fontVariants.inter.regular,
    flex: 1,
    minWidth: 0,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  entryPlaceholder: { color: colors.palette.grey[500] },
  period: { flexDirection: "row", gap: 10 },
  dateEntry: { flex: 1, minWidth: 0 },
  hint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.72 },
});
