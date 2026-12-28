import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import DateField from "@/components/ui/DateField";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import { SelectionMark } from "@/features/chat/components/ChatParts";
import { maskDate } from "@/features/files/file-list-model";
import {
  EMPTY_SEARCH_FILTERS,
  SEARCH_TEXTS,
  findSearchPeriodErrors,
  hasSearchPeriodError,
} from "@/features/chat/search-model";
import useSearchPeople, { useSearchFilterChoices } from "@/features/chat/useSearchPeople";
import { colors, fontVariants } from "@/theme";

/** Campos da folha que abrem a lista de opções. */
export const FILTER_FIELDS = Object.freeze({
  PERSON: "person",
  CONVERSATION: "conversation",
  CATEGORY: "category",
});

// "Todas as categorias" é o texto do CHAT 33.05; os das outras duas listas
// seguem o mesmo modelo, porque o frame as mostra já preenchidas.
const PLACEHOLDERS = Object.freeze({
  [FILTER_FIELDS.PERSON]: "Todas as pessoas",
  [FILTER_FIELDS.CONVERSATION]: "Todas as conversas",
  [FILTER_FIELDS.CATEGORY]: "Todas as categorias",
});

const LABELS = Object.freeze({
  [FILTER_FIELDS.PERSON]: "PESSOA",
  [FILTER_FIELDS.CONVERSATION]: "CONVERSA",
  [FILTER_FIELDS.CATEGORY]: "CATEGORIA",
});

const ACCESSIBLE_NAMES = Object.freeze({
  [FILTER_FIELDS.PERSON]: "Pessoa",
  [FILTER_FIELDS.CONVERSATION]: "Conversa",
  [FILTER_FIELDS.CATEGORY]: "Categoria",
});

function labelOfValue(field, value) {
  if (!value) return null;
  return field === FILTER_FIELDS.CONVERSATION ? value.title : value.name;
}

/** Campo de escolha do CHAT 33.05: o valor (ou o texto de "todas") e a seta. */
function SelectBox({ field, value, expanded, onPress }) {
  const label = labelOfValue(field, value);

  return (
    <View style={styles.field}>
      <Text style={styles.label}>{LABELS[field]}</Text>
      <Pressable
        accessibilityLabel={`${ACCESSIBLE_NAMES[field]}: ${label ?? PLACEHOLDERS[field]}`}
        accessibilityRole="button"
        accessibilityState={{ expanded }}
        onPress={onPress}
        style={({ pressed }) => [styles.box, pressed && styles.pressed]}
      >
        <Text numberOfLines={1} style={[styles.value, !label && styles.placeholder]}>
          {label ?? PLACEHOLDERS[field]}
        </Text>
        <Icon color={colors.palette.grey[500]} name={expanded ? "chevron-up" : "chevron-down"} size={20} />
      </Pressable>
    </View>
  );
}

function OptionList({ field, options, selectedId, onSelect, children }) {
  return (
    <View accessibilityRole="radiogroup" style={styles.options}>
      {children}
      {[{ id: null, label: PLACEHOLDERS[field] }, ...options].map((option) => {
        const checked = (selectedId ?? null) === option.id;

        return (
          <Pressable
            accessibilityLabel={option.label}
            accessibilityRole="radio"
            accessibilityState={{ checked }}
            key={option.id ?? "all"}
            onPress={() => onSelect(option)}
            style={({ pressed }) => [styles.option, pressed && styles.pressed]}
          >
            <SelectionMark checked={checked} single />
            <Text numberOfLines={1} style={styles.optionText}>
              {option.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

function PersonOptions({ context, selected, onSelect }) {
  const [term, setTerm] = useState("");
  const people = useSearchPeople(term, context);

  return (
    <OptionList
      field={FILTER_FIELDS.PERSON}
      onSelect={(option) => onSelect(option.id ? { id: option.id, name: option.label } : null)}
      options={people.items.map((person) => ({ id: person.id, label: person.name }))}
      selectedId={selected?.id}
    >
      <SearchField
        accessibilityLabel="Buscar pessoa"
        appearance={SEARCH_FIELD_APPEARANCES.FRAME}
        onChangeText={setTerm}
        onClear={() => setTerm("")}
        placeholder="Buscar pessoa"
        style={styles.personSearch}
        value={term}
      />
      {people.error ? <FieldError message="Não foi possível carregar as pessoas." /> : null}
      {people.hasMore && !people.isLoading ? (
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label="Carregar mais pessoas"
          onPress={people.loadMore}
          size={BUTTON_SIZES.MEDIUM}
        />
      ) : null}
    </OptionList>
  );
}

/**
 * Folha "Filtros" da busca (SPEC-033, T040; CHAT 33.05): pessoa, período
 * ("De" e "Até", em dd/mm/aaaa), conversa e categoria. As escolhas só valem em
 * "Aplicar filtros"; "Limpar filtros" esvazia o rascunho. Com o período
 * inválido, a folha continua aberta, com o erro, e nada é buscado.
 *
 * Tocar num campo de escolha abre a lista de opções abaixo dele, com "Todas
 * as …" no topo; o CHAT 33.05 só mostra os campos já preenchidos.
 *
 * Quem usa monta a folha só enquanto ela está aberta, para cada abertura
 * começar com os filtros aplicados.
 *
 * @param {object} filters filtros aplicados (`EMPTY_SEARCH_FILTERS`).
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {(filters: object) => void} onApply
 * @param {() => void} onClose
 */
export default function SearchFilterSheet({ filters, context, onApply, onClose }) {
  const [draft, setDraft] = useState(filters ?? EMPTY_SEARCH_FILTERS);
  const [expanded, setExpanded] = useState(null);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const choices = useSearchFilterChoices(context);
  const errors = findSearchPeriodErrors(draft);
  const formatError = isSubmitted ? (errors.from ?? errors.to) : undefined;

  function change(next) {
    setDraft(next);
    setIsSubmitted(false);
  }

  function toggle(field) {
    setExpanded((current) => (current === field ? null : field));
  }

  function choose(field, value) {
    change({ ...draft, [field]: value });
    setExpanded(null);
  }

  function apply() {
    if (hasSearchPeriodError(draft)) {
      setIsSubmitted(true);
      return;
    }
    onApply(draft);
  }

  return (
    <BottomSheet
      footer={
        <>
          <Button
            label="Aplicar filtros"
            onPress={apply}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={SEARCH_TEXTS.clearFilters}
            onPress={() => change(EMPTY_SEARCH_FILTERS)}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
        </>
      }
      onClose={onClose}
      title="Filtros"
      titleInset={false}
      visible
    >
      <SelectBox
        expanded={expanded === FILTER_FIELDS.PERSON}
        field={FILTER_FIELDS.PERSON}
        onPress={() => toggle(FILTER_FIELDS.PERSON)}
        value={draft.person}
      />
      {expanded === FILTER_FIELDS.PERSON ? (
        <PersonOptions
          context={context}
          onSelect={(person) => choose(FILTER_FIELDS.PERSON, person)}
          selected={draft.person}
        />
      ) : null}

      <View style={styles.dates}>
        <DateField
          accessibilityLabel="De"
          invalid={Boolean(errors.order || (isSubmitted && errors.from))}
          label="DE"
          onChangeText={(text) => change({ ...draft, from: maskDate(text) })}
          value={draft.from}
        />
        <DateField
          accessibilityLabel="Até"
          invalid={Boolean(errors.order || (isSubmitted && errors.to))}
          label="ATÉ"
          onChangeText={(text) => change({ ...draft, to: maskDate(text) })}
          value={draft.to}
        />
      </View>
      <FieldError message={errors.order ?? formatError} />

      <SelectBox
        expanded={expanded === FILTER_FIELDS.CONVERSATION}
        field={FILTER_FIELDS.CONVERSATION}
        onPress={() => toggle(FILTER_FIELDS.CONVERSATION)}
        value={draft.conversation}
      />
      {expanded === FILTER_FIELDS.CONVERSATION ? (
        <OptionList
          field={FILTER_FIELDS.CONVERSATION}
          onSelect={(option) =>
            choose(FILTER_FIELDS.CONVERSATION, option.id ? { id: option.id, title: option.label } : null)
          }
          options={choices.conversations.map((conversation) => ({ id: conversation.id, label: conversation.title }))}
          selectedId={draft.conversation?.id}
        />
      ) : null}

      <SelectBox
        expanded={expanded === FILTER_FIELDS.CATEGORY}
        field={FILTER_FIELDS.CATEGORY}
        onPress={() => toggle(FILTER_FIELDS.CATEGORY)}
        value={draft.category}
      />
      {expanded === FILTER_FIELDS.CATEGORY ? (
        <OptionList
          field={FILTER_FIELDS.CATEGORY}
          onSelect={(option) =>
            choose(FILTER_FIELDS.CATEGORY, option.id ? { id: option.id, name: option.label } : null)
          }
          options={choices.categories.map((category) => ({ id: category.id, label: category.name }))}
          selectedId={draft.category?.id}
        />
      ) : null}
      {choices.error ? <FieldError message="Não foi possível carregar as conversas e as categorias." /> : null}
    </BottomSheet>
  );
}

// Valores do CHAT 33.05.
const styles = StyleSheet.create({
  field: { gap: 6 },
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  box: {
    minHeight: 51,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 12,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  value: {
    flex: 1,
    ...fontVariants.inter.regular,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  placeholder: { color: colors.palette.grey[500] },
  dates: { flexDirection: "row", gap: 10 },
  options: {
    gap: 4,
    padding: 8,
    borderWidth: 1,
    borderRadius: 12,
    borderColor: colors.palette.grey[200],
  },
  option: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 10, paddingHorizontal: 6 },
  optionText: {
    flex: 1,
    ...fontVariants.inter.regular,
    fontSize: 15,
    lineHeight: 21,
    color: colors.palette.grey[900],
  },
  // Na web, `flex: 0` vira `flex: 0 1 0%` e o campo encolhe até sumir na coluna.
  personSearch: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", height: 44 },
  button: { borderRadius: 12 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  pressed: { opacity: 0.72 },
});
