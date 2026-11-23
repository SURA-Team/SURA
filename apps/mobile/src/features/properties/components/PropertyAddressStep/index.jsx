import { StyleSheet, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { PROPERTY_FIELD_MESSAGES, maskZipCode } from "@/features/properties/property-form-model";
import {
  ADDRESS_LOOKUP_STATE,
  isZipCodeIncomplete,
} from "@/features/properties/use-property-address-lookup";

// Textos da consulta do CEP (seção 4.1 das Mensagens).
const LOOKUP_HINTS = Object.freeze({
  [ADDRESS_LOOKUP_STATE.LOADING]: "Buscando o endereço…",
  [ADDRESS_LOOKUP_STATE.FOUND]: "Endereço encontrado",
});
export const ZIP_CODE_NOT_FOUND_MESSAGE = "CEP não encontrado. Preencha o endereço abaixo.";

/**
 * Endereço (PROP 02.2 e 04.2; seção 5.2.1). O CEP preenche Estado, Cidade,
 * Logradouro e Bairro pela consulta do Serviço de Usuários
 * (`usePropertyAddressLookup`); os que ela preencheu ficam bloqueados até o
 * CEP mudar. A região é derivada da UF pelo servidor.
 *
 * Sem `addressLookup`, o CEP é um campo comum.
 */
export default function PropertyAddressStep({
  values,
  errors,
  options,
  onChange,
  isEditing,
  notice,
  addressLookup,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;
  const lookupState = addressLookup?.lookupState ?? ADDRESS_LOOKUP_STATE.IDLE;
  const isLookingUp = lookupState === ADDRESS_LOOKUP_STATE.LOADING;
  const isNotFound = lookupState === ADDRESS_LOOKUP_STATE.NOT_FOUND;
  // Com a consulta, o CEP incompleto já aparece como erro (seção 5.2.1).
  const isIncomplete = Boolean(addressLookup) && isZipCodeIncomplete(values.zipCode);
  let zipCodeNotice;
  if (isIncomplete) zipCodeNotice = PROPERTY_FIELD_MESSAGES.zipCode;
  else if (isNotFound) zipCodeNotice = ZIP_CODE_NOT_FOUND_MESSAGE;
  const isLocked = (field) => addressLookup?.lockedFields.includes(field) ?? false;
  const stateLabel =
    options.states?.find((option) => option.value === values.stateCode)?.label ??
    values.stateCode;

  function changeZipCode(value) {
    const masked = maskZipCode(value);

    if (addressLookup) addressLookup.changeZipCode(masked, onChange);
    else onChange("zipCode", masked);
  }

  return (
    <FormSection
      appearance={appearance}
      description="Informe a localização da propriedade."
      title="Endereço"
    >
      {notice ? <InlineNotice message={notice} /> : null}

      <TextField
        appearance={appearance}
        error={errors.zipCode ?? zipCodeNotice}
        errorTone={errors.zipCode || isIncomplete ? "error" : "warning"}
        hint={LOOKUP_HINTS[lookupState]}
        keyboardType="number-pad"
        label="CEP"
        onChangeText={changeZipCode}
        placeholder="Ex.: 80420-100"
        value={values.zipCode}
      />

      {/* Esmaecidos e sem toque enquanto a consulta não volta. */}
      <View
        pointerEvents={isLookingUp ? "none" : "auto"}
        style={[styles.fields, isLookingUp && styles.dimmed]}
      >
        {isLocked("stateCode") ? (
          <TextField error={errors.stateCode} label="Estado" locked value={stateLabel} />
        ) : (
          <SelectField
            appearance={appearance}
            error={errors.stateCode}
            label="Estado"
            onChange={(value) => onChange("stateCode", value)}
            options={options.states}
            placeholder="Selecione o estado"
            value={values.stateCode}
          />
        )}

        <TextField
          appearance={appearance}
          autoCapitalize="words"
          error={errors.city}
          label="Cidade"
          locked={isLocked("city")}
          onChangeText={(value) => onChange("city", value)}
          placeholder="Ex.: Curitiba"
          value={values.city}
        />

        <TextField
          appearance={appearance}
          error={errors.street}
          label="Logradouro"
          locked={isLocked("street")}
          onChangeText={(value) => onChange("street", value)}
          placeholder="Ex.: Rua Bento Viana"
          value={values.street}
        />

        <TextField
          appearance={appearance}
          error={errors.number}
          label="Número"
          onChangeText={(value) => onChange("number", value)}
          placeholder="Ex.: 1250"
          value={values.number}
        />

        <TextField
          appearance={appearance}
          error={errors.complement}
          label="Complemento (opcional)"
          onChangeText={(value) => onChange("complement", value)}
          placeholder="Ex.: Bloco B"
          value={values.complement}
        />

        <TextField
          appearance={appearance}
          error={errors.district}
          label="Bairro"
          locked={isLocked("district")}
          onChangeText={(value) => onChange("district", value)}
          placeholder="Ex.: Batel"
          value={values.district}
        />
      </View>
    </FormSection>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 16 },
  dimmed: { opacity: 0.55 },
});
