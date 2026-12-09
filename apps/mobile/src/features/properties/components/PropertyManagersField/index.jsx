import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { fieldStyles } from "@/components/ui/TextField";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import PropertyManagersSheet, {
  MANAGER_CANDIDATES_UNAVAILABLE,
} from "@/features/properties/components/PropertyManagersSheet";
import {
  PROPERTY_MANAGERS_LIMIT,
  addPropertyManager,
  canAddPropertyManager,
  removePropertyManager,
  setPrimaryPropertyManager,
} from "@/features/properties/property-form-model";
import { colors, fontVariants, typography } from "@/theme";

/** "1 responsável", "2 responsáveis" e, no limite, "5 de 5 responsáveis". */
export function formatManagersCount(count) {
  if (count >= PROPERTY_MANAGERS_LIMIT) {
    return `${count} de ${PROPERTY_MANAGERS_LIMIT} responsáveis`;
  }

  return count === 1 ? "1 responsável" : `${count} responsáveis`;
}

/**
 * Responsáveis da propriedade, de 1 a 5, com um principal (SPEC-013), no
 * cadastro e na edição (PROP 13.01 a 13.06 e 13.11) e no pop-up de reativação
 * (PROP 13.18).
 *
 * - Sem ninguém: a orientação e "Adicionar responsável" (PROP 13.01).
 * - Com pessoas: o contador, a lista com o selo "Principal", "Tornar
 *   principal" e o "x", e a explicação do principal (PROP 13.03).
 * - "Adicionar responsável" abre a folha com busca e seleção múltipla
 *   (PROP 13.02); com 5, fica desabilitado, com o aviso do limite (PROP 13.30).
 * - Os candidatos são carregados ao abrir o campo. Se o servidor não responde,
 *   o campo fica "Indisponível" (PROP 13.06) e avisa `onAvailabilityChange`,
 *   para o formulário segurar o avanço.
 *
 * O aplicativo só monta a lista, deixa de oferecer a adição com 5 e mostra a
 * recusa em `error`; o servidor confere tudo (constituição, VIII).
 *
 * @param {{ id: string, name?: string, primary: boolean }[]} managers
 * @param {(managers: object[], added?: object[]) => void} onChange recebe a
 *   lista nova e, quando houve adição, as pessoas escolhidas na folha.
 * @param {(query: string) => Promise<object[]>} onSearch busca de candidatos.
 * @param {(available: boolean) => void} [onAvailabilityChange]
 */
export default function PropertyManagersField({
  managers = [],
  onChange,
  onSearch,
  error,
  onAvailabilityChange,
}) {
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [initialCandidates, setInitialCandidates] = useState(null);
  const [isUnavailable, setIsUnavailable] = useState(false);
  const count = managers.length;
  const canAdd = canAddPropertyManager(managers);

  useEffect(() => {
    let active = true;

    onSearch("")
      .then((items) => {
        if (!active) return;
        setInitialCandidates(items);
        setIsUnavailable(false);
      })
      .catch(() => {
        if (active) setIsUnavailable(true);
      });

    return () => {
      active = false;
    };
  }, [onSearch]);

  useEffect(() => {
    onAvailabilityChange?.(!isUnavailable);
  }, [isUnavailable, onAvailabilityChange]);

  const handleConfirm = useCallback(
    (people) => {
      const next = people.reduce((list, person) => addPropertyManager(list, person), managers);

      setIsSheetOpen(false);
      if (next !== managers) onChange(next, people);
    },
    [managers, onChange],
  );

  function renderHeader() {
    return (
      <View style={styles.header}>
        <Text style={[fieldStyles.label, styles.label]}>Responsáveis</Text>
        {count > 0 ? <Text style={styles.count}>{formatManagersCount(count)}</Text> : null}
      </View>
    );
  }

  // Sem conseguir carregar as pessoas e sem ninguém escolhido (PROP 13.06).
  if (isUnavailable && count === 0) {
    return (
      <View style={styles.container}>
        {renderHeader()}
        <View accessibilityState={{ disabled: true }} style={styles.unavailable}>
          <Text style={styles.unavailableText}>Indisponível</Text>
          <Icon color={colors.palette.grey[500]} name="alert-circle" size={18} />
        </View>
        <FieldError message={MANAGER_CANDIDATES_UNAVAILABLE} tone="warning" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {renderHeader()}

      {count === 0 ? (
        <>
          {error ? (
            <FieldError message={error} />
          ) : (
            <Text style={styles.hint}>Escolha uma ou mais pessoas. Uma delas será a principal.</Text>
          )}
        </>
      ) : (
        <>
          <PropertyManagersList
            invalid={Boolean(error)}
            managers={managers}
            onRemove={(id) => onChange(removePropertyManager(managers, id))}
            onSetPrimary={(id) => onChange(setPrimaryPropertyManager(managers, id))}
          />
          {error ? (
            <FieldError message={error} />
          ) : count > 1 ? (
            <Text style={styles.hint}>
              A pessoa principal toma as decisões e faz as aprovações da propriedade.
            </Text>
          ) : null}
        </>
      )}

      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        disabled={!canAdd || isUnavailable}
        label="Adicionar responsável"
        onPress={() => setIsSheetOpen(true)}
        size={BUTTON_SIZES.LARGE}
      />
      {canAdd ? null : (
        <Text style={styles.hint}>
          Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.
        </Text>
      )}
      {isUnavailable && count > 0 ? (
        <FieldError message={MANAGER_CANDIDATES_UNAVAILABLE} tone="warning" />
      ) : null}

      {/* Montada só aberta: cada abertura começa sem busca nem marcações. */}
      {isSheetOpen ? (
        <PropertyManagersSheet
          excludedIds={managers.map((manager) => manager.id)}
          initialItems={initialCandidates}
          onClose={() => setIsSheetOpen(false)}
          onConfirm={handleConfirm}
          onSearch={onSearch}
          remaining={PROPERTY_MANAGERS_LIMIT - count}
          visible
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 10 },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  label: { marginBottom: 0 },
  count: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  hint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  unavailable: {
    minHeight: 48,
    paddingHorizontal: 16,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderRadius: 8,
    backgroundColor: colors.palette.grey[200],
  },
  unavailableText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
});
