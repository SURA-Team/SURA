import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import OptionSheet from "@/components/ui/OptionSheet";
import FormField from "@/features/auth/components/FormField";
import {
  FOUND_FIELD_STYLE,
  LOCKED_FIELD_STYLE,
  errorFieldStyle,
} from "@/features/first-access/components/registration-field-styles";
import {
  MESSAGES,
  STATE_OPTIONS,
  describeState,
  maskPostalCode,
} from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

export const LOOKUP_STATE = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  FOUND: "found",
  // `ADDRESS_NOT_FOUND`, inclusive com o ViaCEP sem resposta (USR 17.09).
  NOT_FOUND: "not-found",
  // O próprio Serviço de Usuários não respondeu: rede, 5xx ou tempo esgotado
  // (USR 17.10; D7 do plano).
  UNAVAILABLE: "unavailable",
});

const WARNING_MESSAGES = Object.freeze({
  [LOOKUP_STATE.NOT_FOUND]: MESSAGES.POSTAL_CODE_NOT_FOUND,
  [LOOKUP_STATE.UNAVAILABLE]: MESSAGES.POSTAL_CODE_UNAVAILABLE,
});

/** Situação da consulta abaixo do CEP (USR 17.07 a 17.10). */
function PostalCodeStatus({ lookupState, error }) {
  if (error) return null;

  if (lookupState === LOOKUP_STATE.LOADING) {
    return <Text style={styles.statusText}>{MESSAGES.POSTAL_CODE_LOADING}</Text>;
  }

  if (lookupState === LOOKUP_STATE.FOUND) {
    return (
      <View style={styles.statusRow}>
        <Icon color={colors.status.successText} name="check" size={12} />
        <Text style={[styles.statusText, styles.found]}>{MESSAGES.POSTAL_CODE_FOUND}</Text>
      </View>
    );
  }

  const warning = WARNING_MESSAGES[lookupState];
  if (warning) {
    return (
      <Text accessibilityLiveRegion="polite" style={[styles.statusText, styles.warning]}>
        {warning}
      </Text>
    );
  }

  return null;
}

/**
 * "Estado" com a aparência dos demais campos da etapa (USR 17.07 a 17.11): o
 * nome da UF e, ao tocar, a lista das 27 numa folha na base da tela.
 */
function StateField({ value, error, onChange }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Pressable
        accessibilityLabel="Estado"
        accessibilityRole="button"
        accessibilityState={{ expanded: isOpen, invalid: Boolean(error) }}
        accessibilityValue={{ text: describeState(value) || "Selecione" }}
        onPress={() => setIsOpen(true)}
      >
        {/* O campo é só a aparência; o toque fica com o Pressable. */}
        <View pointerEvents="none">
          <FormField
            editable={false}
            error={error}
            iconRight="chevron-down"
            iconRightColor={colors.icon.muted}
            inputContainerStyle={errorFieldStyle(error)}
            label="Estado"
            placeholder="Selecione"
            value={describeState(value)}
          />
        </View>
      </Pressable>
      <OptionSheet
        onClose={() => setIsOpen(false)}
        onSelect={(option) => {
          onChange(option.value);
          setIsOpen(false);
        }}
        options={STATE_OPTIONS}
        title="Estado"
        value={value}
        visible={isOpen}
      />
    </>
  );
}

/**
 * Etapa "Endereço" (USR 17.07 a 17.11; seção 8.1). O CEP preenche Estado,
 * Cidade, Logradouro e Bairro pela consulta do Serviço de Usuários; os que ela
 * preencheu (`lockedFields`) ficam travados, com o cadeado, e só mudam
 * corrigindo o CEP. O que ela devolveu vazio, como logradouro e bairro de cidade
 * com CEP único (ADR-027), e tudo quando não há resultado ficam livres para o
 * preenchimento manual. Número e complemento são sempre editáveis.
 *
 * @param {boolean} [postalCodeInvalid] CEP digitado fora do formato: os demais
 *   campos ficam esmaecidos (USR 17.11).
 */
export default function RegistrationAddressStep({
  values,
  errors,
  lookupState,
  lockedFields = [],
  postalCodeInvalid,
  disabled,
  onChange,
  onPostalCodeBlur,
}) {
  const isLoading = lookupState === LOOKUP_STATE.LOADING;
  const isDimmed = isLoading || postalCodeInvalid;
  const isLocked = (field) => lockedFields.includes(field);
  // O campo travado também mostra a recusa do servidor (`details.fields`).
  const fieldProps = (field) =>
    isLocked(field)
      ? {
          editable: false,
          error: errors[field],
          iconRight: "lock",
          iconRightColor: colors.icon.muted,
          inputContainerStyle: LOCKED_FIELD_STYLE,
          accessibilityState: { disabled: true },
        }
      : { error: errors[field], inputContainerStyle: errorFieldStyle(errors[field]) };
  const hasWarning = Boolean(WARNING_MESSAGES[lookupState]) && !errors.postalCode;
  const postalCodeStyle = hasWarning
    ? styles.warningBorder
    : lookupState === LOOKUP_STATE.FOUND && !errors.postalCode
      ? FOUND_FIELD_STYLE
      : undefined;

  return (
    <View pointerEvents={disabled ? "none" : "auto"} style={[styles.fields, disabled && styles.dimmed]}>
      <View style={styles.group}>
        <FormField
          error={errors.postalCode}
          inputContainerStyle={postalCodeStyle}
          keyboardType="number-pad"
          label="CEP"
          maxLength={9}
          onBlur={onPostalCodeBlur}
          onChangeText={(text) => onChange("postalCode", maskPostalCode(text))}
          placeholder="00000-000"
          value={values.postalCode}
        />
        <PostalCodeStatus error={errors.postalCode} lookupState={lookupState} />
      </View>

      {/* Esmaecidos e sem toque enquanto a consulta não volta ou o CEP está
        fora do formato. */}
      <View
        pointerEvents={isDimmed ? "none" : "auto"}
        style={[styles.fields, isDimmed && styles.dimmed]}
        testID="address-fields"
      >
        <View style={styles.row}>
          <View style={styles.half}>
            {isLocked("state") ? (
              <FormField {...fieldProps("state")} label="Estado" value={describeState(values.state)} />
            ) : (
              <StateField error={errors.state} onChange={(value) => onChange("state", value)} value={values.state} />
            )}
          </View>
          <View style={styles.half}>
            <FormField
              {...fieldProps("city")}
              autoCapitalize="words"
              label="Cidade"
              onChangeText={(text) => onChange("city", text)}
              placeholder="Ex.: Curitiba"
              value={values.city}
            />
          </View>
        </View>
        <FormField
          {...fieldProps("street")}
          label="Logradouro"
          onChangeText={(text) => onChange("street", text)}
          placeholder="Ex.: Rua XV de Novembro"
          value={values.street}
        />
        <View style={styles.row}>
          <View style={styles.number}>
            <FormField
              keyboardType="number-pad"
              label="Número"
              onChangeText={(text) => onChange("number", text)}
              placeholder="Ex.: 1200"
              value={values.number}
            />
          </View>
          <View style={styles.complement}>
            <FormField
              label="Complemento"
              onChangeText={(text) => onChange("complement", text)}
              optional
              placeholder="Ex.: Bloco B, sala 2"
              value={values.complement}
            />
          </View>
        </View>
        <FormField
          {...fieldProps("district")}
          label="Bairro"
          onChangeText={(text) => onChange("district", text)}
          placeholder="Ex.: Centro"
          value={values.district}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 20 },
  group: { gap: 8 },
  // Estado e Cidade, e Número e Complemento, lado a lado (USR 17.08).
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  half: { flex: 1 },
  number: { flex: 1 },
  complement: { flex: 1.7 },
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
