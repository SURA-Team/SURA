import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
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
import { formatManagerName } from "@/features/properties/property-presentation";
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
 * @param {string} [emptyHint] orientação da lista vazia: a do cadastro (PROP
 *   13.01) ou a da reativação (PROP 13.18).
 * @param {boolean} [showPrimaryHint] a frase sobre a pessoa principal, com
 *   dois ou mais responsáveis: só o cadastro a mostra (PROP 13.03); a edição
 *   (PROP 13.11) e a reativação (PROP 13.19) não.
 * @param {boolean} [isEditing] edição da propriedade ativa: o último
 *   responsável não sai (PROP 13.13, FR-004) e trocar o principal pede
 *   confirmação (PROP 13.14).
 * @param {"default" | "frame"} [variant] `frame` é o campo do cadastro (PROP 13.03), da edição (PROP 13.11) e
 *   do pop-up de reativação (PROP 13.18 e 13.19): rótulo em 13, sem espaçamento
 *   entre as letras, contagem e orientação em cinza 500 e 8 entre os blocos.
 */
export default function PropertyManagersField({
  managers = [],
  onChange,
  onSearch,
  error,
  onAvailabilityChange,
  isEditing = false,
  showPrimaryHint = !isEditing,
  emptyHint = "Escolha uma ou mais pessoas. Uma delas será a principal.",
  variant = "default",
}) {
  const isFrame = variant === "frame";
  const errorTone = isFrame ? FIELD_ERROR_TONES.FRAME : FIELD_ERROR_TONES.ERROR;
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [pendingPrimaryId, setPendingPrimaryId] = useState(null);
  const [initialCandidates, setInitialCandidates] = useState(null);
  const [isUnavailable, setIsUnavailable] = useState(false);
  const count = managers.length;
  const canAdd = canAddPropertyManager(managers);
  const isOnlyManager = isEditing && count === 1;
  const currentPrimary = managers.find((manager) => manager.primary);
  const pendingPrimary = managers.find((manager) => manager.id === pendingPrimaryId);

  /**
   * Na edição, trocar um principal que já existe pede confirmação (PROP 13.14);
   * sem principal (depois de retirá-lo, PROP 13.12) e no cadastro, troca direto.
   */
  function handleSetPrimary(id) {
    if (isEditing && currentPrimary) {
      setPendingPrimaryId(id);
      return;
    }
    onChange(setPrimaryPropertyManager(managers, id));
  }

  function confirmPrimaryChange() {
    onChange(setPrimaryPropertyManager(managers, pendingPrimaryId));
    setPendingPrimaryId(null);
  }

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
        <Text style={[fieldStyles.label, styles.label, isFrame && frameStyles.label]}>Responsáveis</Text>
        {count > 0 ? (
          <Text style={[styles.count, isFrame && frameStyles.count]}>{formatManagersCount(count)}</Text>
        ) : null}
      </View>
    );
  }

  // Sem conseguir carregar as pessoas e sem ninguém escolhido (PROP 13.06).
  if (isUnavailable && count === 0) {
    return (
      <View style={[styles.container, isFrame && frameStyles.container]}>
        {renderHeader()}
        <View
          accessibilityState={{ disabled: true }}
          style={[styles.unavailable, isFrame && frameStyles.unavailable]}
        >
          <Text style={[styles.unavailableText, isFrame && frameStyles.unavailableText]}>
            Indisponível
          </Text>
          <Icon color={colors.palette.grey[500]} name="alert-circle" size={18} />
        </View>
        <FieldError message={MANAGER_CANDIDATES_UNAVAILABLE} tone="warning" />
      </View>
    );
  }

  return (
    <View style={[styles.container, isFrame && frameStyles.container]}>
      {renderHeader()}

      {count === 0 ? (
        <>
          {error ? (
            <FieldError message={error} tone={errorTone} />
          ) : (
            <Text style={[styles.hint, isFrame && frameStyles.hint]}>{emptyHint}</Text>
          )}
        </>
      ) : (
        <>
          <PropertyManagersList
            invalid={Boolean(error)}
            managers={managers}
            onRemove={(id) => onChange(removePropertyManager(managers, id))}
            onSetPrimary={handleSetPrimary}
            removeDisabled={isOnlyManager}
            variant={variant}
          />
          {error ? (
            <FieldError message={error} tone={errorTone} />
          ) : isOnlyManager ? (
            <Text style={[styles.hint, isFrame && frameStyles.hint]}>
              Toda propriedade ativa precisa de pelo menos um responsável. Adicione outra pessoa
              antes de retirar esta.
            </Text>
          ) : count > 1 && showPrimaryHint ? (
            <Text style={[styles.hint, isFrame && frameStyles.hint]}>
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
        <Text style={[styles.hint, isFrame && frameStyles.hint]}>
          Já são 5 responsáveis, o máximo. Retire alguém para adicionar outra pessoa.
        </Text>
      )}
      {isUnavailable && count > 0 ? (
        <FieldError message={MANAGER_CANDIDATES_UNAVAILABLE} tone="warning" />
      ) : null}

      <AppModal
        variant="frame"
        description={
          currentPrimary
            ? `${formatManagerName(currentPrimary)} continua como responsável, mas deixa de ser a principal.`
            : ""
        }
        iconName="star"
        onRequestClose={() => setPendingPrimaryId(null)}
        primaryAction={{ label: "Sim, trocar principal", onPress: confirmPrimaryChange }}
        secondaryAction={{ label: "Cancelar" }}
        title={pendingPrimary ? `Tornar ${formatManagerName(pendingPrimary)} a principal?` : ""}
        visible={Boolean(pendingPrimary)}
      />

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

// Valores do PROP 13.03, do PROP 13.18 e do PROP 13.19 ("Campo — Responsáveis").
const frameStyles = StyleSheet.create({
  container: { gap: 8 },
  label: {
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    color: colors.palette.grey[600],
  },
  count: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  hint: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  // Na mesma altura e com os cantos dos campos do cadastro.
  unavailable: { minHeight: 51, paddingHorizontal: 14, borderRadius: 12 },
  unavailableText: { fontSize: 16, lineHeight: 23 },
});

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
