import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineSelect from "@/components/ui/InlineSelect";
import { taskButtonStyles } from "@/features/tasks/task-button-styles";
import {
  NO_FILTER,
  propertyNameOf,
  propertyOptionsOf,
  sectorNameOf,
  sectorOptionsOf,
  sectorValueOf,
  withProperty,
  withSector,
} from "@/features/tasks/team/team-panel-model";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 38.08 a 38.10. Os marcados com PENDENTE não estão nos frames.
const TEXTS = Object.freeze({
  property: "Propriedade",
  sector: "Setor",
  sheetTitle: "Filtrar equipe",
  // PENDENTE (UX/UI): o campo sem escolha não está nos frames.
  allProperties: "Todas as propriedades",
  allSectors: "Todos os setores",
  hint: "Os indicadores e a lista mostram só as pessoas da equipe escolhida.",
  apply: "Aplicar filtros",
  clear: "Limpar filtros",
});

/** Pílula sem escolha, que abre a folha (TAR 38.08). */
function FilterPill({ icon, label, onPress, disabled }) {
  return (
    <Pressable
      accessibilityLabel={`Filtrar por ${label.toLowerCase()}`}
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.pill,
        disabled && styles.disabled,
        pressed && styles.pressed,
      ]}
    >
      <Icon color={colors.palette.grey[600]} name={icon} size={16} />
      <Text style={styles.pillText}>{label}</Text>
      <Icon color={colors.palette.grey[600]} name="chevron-down" size={16} />
    </Pressable>
  );
}

/** Pílula aplicada: o nome reabre a folha, e o "x" tira o filtro (TAR 38.10). */
function AppliedPill({ icon, label, field, onPress, onRemove, disabled }) {
  return (
    <View style={[styles.pill, styles.applied, disabled && styles.disabled]}>
      <Pressable
        accessibilityLabel={`${field}: ${label}. Trocar`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        onPress={onPress}
        style={({ pressed }) => [styles.appliedName, pressed && styles.pressed]}
      >
        <Icon color={colors.text.onBrand} name={icon} size={16} />
        <Text numberOfLines={1} style={[styles.pillText, styles.appliedText]}>
          {label}
        </Text>
      </Pressable>
      <Pressable
        accessibilityLabel={`Remover o filtro ${label}`}
        accessibilityRole="button"
        accessibilityState={{ disabled }}
        disabled={disabled}
        // Com os 32 da área, o toque tem 44.
        hitSlop={6}
        onPress={onRemove}
        style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
      >
        <Icon color={colors.text.onBrand} name="x" size={20} />
      </Pressable>
    </View>
  );
}

/**
 * Folha "Filtrar equipe" (TAR 38.09). Guarda o rascunho, que começa no filtro aplicado a
 * cada abertura; os números só mudam em `onApply`. Fechar descarta.
 */
function TeamFilterSheet({ units, applied, onApply, onClose }) {
  const [draft, setDraft] = useState(applied);
  const [openSelect, setOpenSelect] = useState(null);
  const selectProps = (key) => ({
    iconSize: 20,
    isOpen: openSelect === key,
    labelStyle: styles.fieldLabel,
    onOpenChange: (isOpen) => setOpenSelect(isOpen ? key : null),
    selectStyle: styles.field,
    textStyle: styles.fieldText,
  });

  return (
    <BottomSheet
      footer={
        <>
          <Button
            label={TEXTS.apply}
            onPress={() => onApply(draft)}
            size={BUTTON_SIZES.LARGE}
            {...taskButtonStyles()}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={TEXTS.clear}
            onPress={() => onApply(NO_FILTER)}
            size={BUTTON_SIZES.LARGE}
            {...taskButtonStyles({ buttonStyle: BUTTON_STYLES.CLEAR })}
          />
        </>
      }
      onClose={onClose}
      title={TEXTS.sheetTitle}
      visible
    >
      <InlineSelect
        {...selectProps("property")}
        label={TEXTS.property}
        onChange={(value) => setDraft((current) => withProperty(current, value))}
        options={[{ label: TEXTS.allProperties, value: null }, ...propertyOptionsOf(units)]}
        placeholder={TEXTS.allProperties}
        value={draft.propertyId}
      />
      <InlineSelect
        {...selectProps("sector")}
        label={TEXTS.sector}
        onChange={(value) =>
          setDraft((current) =>
            value === null ? { ...current, sectorId: null } : withSector(units, value),
          )
        }
        options={[
          { label: TEXTS.allSectors, value: null },
          ...sectorOptionsOf(units, draft.propertyId),
        ]}
        placeholder={TEXTS.allSectors}
        value={sectorValueOf(draft)}
      />
      <Text style={styles.hint}>{TEXTS.hint}</Text>
    </BottomSheet>
  );
}

/**
 * Filtro por propriedade e setor do Painel da equipe (SPEC-038, história 4; TAR 38.08 a
 * 38.10). Só aparece para quem tem mais de uma unidade (cenário 4.3), o que fica com
 * quem usa.
 *
 * O setor só vale com a propriedade, como no contrato: tirar a propriedade tira o setor.
 *
 * @param {object[]} units as `TeamUnit`s do gestor.
 * @param {{ propertyId: string | null, sectorId: string | null }} filter o aplicado.
 * @param {(filter: object) => void} onApply
 * @param {boolean} [disabled] sem conexão, os números não mudam.
 */
export default function TeamFilter({ units, filter, onApply, disabled = false }) {
  const [isOpen, setIsOpen] = useState(false);
  const open = () => setIsOpen(true);

  function apply(next) {
    setIsOpen(false);
    onApply(next);
  }

  return (
    <View style={styles.pills}>
      {filter.propertyId === null ? (
        <FilterPill disabled={disabled} icon="building-regular" label={TEXTS.property} onPress={open} />
      ) : (
        <AppliedPill
          disabled={disabled}
          field={TEXTS.property}
          icon="building-regular"
          label={propertyNameOf(units, filter.propertyId)}
          onPress={open}
          onRemove={() => onApply(NO_FILTER)}
        />
      )}
      {filter.sectorId === null ? (
        <FilterPill disabled={disabled} icon="users-regular" label={TEXTS.sector} onPress={open} />
      ) : (
        <AppliedPill
          disabled={disabled}
          field={TEXTS.sector}
          icon="users-regular"
          label={sectorNameOf(units, filter.sectorId)}
          onPress={open}
          onRemove={() => onApply({ ...filter, sectorId: null })}
        />
      )}
      {isOpen ? (
        <TeamFilterSheet
          applied={filter}
          onApply={apply}
          onClose={() => setIsOpen(false)}
          units={units}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  pills: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  pill: {
    minHeight: 43,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  pillText: {
    ...fontVariants.inter.medium,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  // Roxa, sem borda, com o ícone junto do nome e o "x" numa área de 32 (TAR 38.10).
  applied: {
    minHeight: 42,
    maxWidth: "100%",
    paddingLeft: 12,
    paddingRight: 6,
    gap: 0,
    borderWidth: 0,
    backgroundColor: colors.brand.primary,
  },
  appliedName: { minHeight: 42, flexShrink: 1, flexDirection: "row", alignItems: "center" },
  appliedText: { color: colors.text.onBrand },
  remove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  fieldLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    textTransform: "uppercase",
    color: colors.palette.grey[600],
  },
  field: { minHeight: 51, paddingHorizontal: 14, borderWidth: 1 },
  fieldText: { fontSize: 16, lineHeight: 23, color: colors.palette.grey[900] },
  hint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  disabled: { opacity: 0.5 },
  pressed: { opacity: 0.72 },
});
