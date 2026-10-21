import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import FormField from "@/features/auth/components/FormField";
import {
  MESSAGES,
  maskPostalCode,
} from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

export const LOOKUP_STATE = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  FOUND: "found",
  NOT_FOUND: "not-found",
});

const LOCKED_FIELD_STYLE = { backgroundColor: colors.status.neutralBackground, borderColor: colors.border.default };

/** Situação da consulta abaixo do CEP (USR 03.2, 03.3 e 03.12). */
function PostalCodeStatus({ lookupState, error }) {
  if (error) return null;

  if (lookupState === LOOKUP_STATE.LOADING) {
    return <Text style={styles.statusText}>Buscando o endereço…</Text>;
  }

  if (lookupState === LOOKUP_STATE.FOUND) {
    return (
      <View style={styles.statusRow}>
        <Icon color={colors.status.successText} name="check" size={12} />
        <Text style={[styles.statusText, styles.found]}>Endereço encontrado</Text>
      </View>
    );
  }

  if (lookupState === LOOKUP_STATE.NOT_FOUND) {
    return (
      <Text accessibilityLiveRegion="polite" style={[styles.statusText, styles.warning]}>
        {MESSAGES.POSTAL_CODE_NOT_FOUND}
      </Text>
    );
  }

  return null;
}

/**
 * Etapa "Endereço" (seção 8.1). O CEP preenche rua, bairro e cidade/UF pela
 * consulta do Serviço de Usuários; os que ela preencheu (`lockedFields`) ficam
 * com aparência de bloqueados e só mudam corrigindo o CEP. O que ela devolveu
 * vazio, como rua e bairro de cidade com CEP único (ADR-027), e tudo quando não
 * há resultado ficam livres para o preenchimento manual. Número e complemento
 * são sempre editáveis.
 */
export default function RegistrationAddressStep({
  values,
  errors,
  lookupState,
  lockedFields = [],
  disabled,
  onChange,
}) {
  const isLoading = lookupState === LOOKUP_STATE.LOADING;
  const lockedProps = (field) =>
    lockedFields.includes(field)
      ? { editable: false, inputContainerStyle: LOCKED_FIELD_STYLE, accessibilityState: { disabled: true } }
      : {};

  return (
    <View pointerEvents={disabled ? "none" : "auto"} style={[styles.fields, disabled && styles.dimmed]}>
      <View style={styles.group}>
        <FormField
          error={errors.postalCode}
          inputContainerStyle={
            lookupState === LOOKUP_STATE.NOT_FOUND && !errors.postalCode ? styles.warningBorder : undefined
          }
          keyboardType="number-pad"
          label="CEP"
          maxLength={9}
          onChangeText={(text) => onChange("postalCode", maskPostalCode(text))}
          placeholder="00000-000"
          value={values.postalCode}
        />
        <PostalCodeStatus error={errors.postalCode} lookupState={lookupState} />
      </View>

      <View pointerEvents={isLoading ? "none" : "auto"} style={[styles.fields, isLoading && styles.dimmed]}>
        <FormField
          {...lockedProps("street")}
          error={errors.street}
          label="Rua"
          onChangeText={(text) => onChange("street", text)}
          placeholder="Nome da rua"
          value={values.street}
        />
        <FormField
          {...lockedProps("district")}
          error={errors.district}
          label="Bairro"
          onChangeText={(text) => onChange("district", text)}
          placeholder="Bairro"
          value={values.district}
        />
        <FormField
          {...lockedProps("cityState")}
          autoCapitalize="words"
          error={errors.cityState}
          label="Cidade / UF"
          onChangeText={(text) => onChange("cityState", text)}
          placeholder="Curitiba / PR"
          value={values.cityState}
        />
        <FormField
          keyboardType="number-pad"
          label="Número"
          onChangeText={(text) => onChange("number", text)}
          placeholder="Número"
          value={values.number}
        />
        <FormField
          label="Complemento"
          onChangeText={(text) => onChange("complement", text)}
          placeholder="Apto, bloco..."
          value={values.complement}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 20 },
  group: { gap: 8 },
  dimmed: { opacity: 0.55 },
  statusRow: { marginTop: -2, flexDirection: "row", alignItems: "center", gap: 6 },
  statusText: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    marginTop: -2,
    color: colors.text.secondary,
  },
  found: { marginTop: 0, color: colors.status.successText },
  warning: { color: colors.status.warningText },
  warningBorder: { borderColor: colors.status.warningText, borderWidth: 2 },
});
