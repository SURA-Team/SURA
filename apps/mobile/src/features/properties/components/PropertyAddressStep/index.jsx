import { StyleSheet, useWindowDimensions, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES, HINT_TONES, HintedField } from "@/components/ui/TextField";
import { PROPERTY_FIELD_MESSAGES, maskZipCode } from "@/features/properties/property-form-model";
import { getStateName, getStateNameOptions } from "@/features/properties/property-presentation";
import {
  ADDRESS_LOOKUP_STATE,
  isZipCodeIncomplete,
} from "@/features/properties/use-property-address-lookup";

// Textos da consulta do CEP (PROP 05.06 a 05.10).
const LOOKUP_HINTS = Object.freeze({
  [ADDRESS_LOOKUP_STATE.LOADING]: "Buscando o endereço…",
  [ADDRESS_LOOKUP_STATE.FOUND]: "Endereço encontrado",
});
// Cor e ícone de cada dica, como no autocadastro (USR 03.12 e 03.2).
const LOOKUP_HINT_TONES = Object.freeze({
  [ADDRESS_LOOKUP_STATE.LOADING]: HINT_TONES.INFO,
  [ADDRESS_LOOKUP_STATE.FOUND]: HINT_TONES.SUCCESS,
});
export const ZIP_CODE_NOT_FOUND_MESSAGE = "CEP não encontrado. Preencha o endereço abaixo.";
export const ZIP_CODE_UNAVAILABLE_MESSAGE =
  "Não foi possível buscar o endereço agora. Preencha abaixo.";

// Larguras de tela a partir das quais cada par cabe lado a lado. Com menos que isso,
// "Florianópolis" e "Pernambuco" quebrariam no meio da palavra, e "Complemento" e
// "Opcional" não caberiam em meia linha.
const STATE_AND_CITY_MIN_WIDTH = 390;
const NUMBER_AND_COMPLEMENT_MIN_WIDTH = 360;
// Largura do Número no PROP 05.07; o Complemento fica com o resto da linha.
const NUMBER_FIELD_WIDTH = 120;

// Referência do endereço gravado fora do formato novo (PROP 05.31).
export const ADDRESS_REFERENCE_TITLE = "Preencha o endereço nos campos novos";
export function formatAddressReference(addressLine) {
  return `Endereço salvo antes: "${addressLine}". Preencha os campos abaixo. Ele só muda quando você salvar.`;
}

/**
 * Endereço (PROP 05.05 a 05.11, 05.30, 05.31 e 05.36; seção 5.2.1). O CEP preenche Estado, Cidade,
 * Logradouro e Bairro pela consulta do Serviço de Estrutura Organizacional
 * (`usePropertyAddressLookup`); os que ela preencheu ficam bloqueados até o
 * CEP mudar. A região é derivada da UF pelo servidor.
 *
 * Estado e Cidade dividem uma linha, e Número e Complemento, outra (PROP 05.07).
 * Em tela estreita ou com a letra do sistema maior, ficam um embaixo do outro.
 *
 * Na edição, o endereço gravado que não volta ao mesmo texto pela regra de ida
 * e volta não é separado: os quatro campos ficam vazios e o texto aparece como
 * referência (`values.addressReference`; SPEC-005, D7).
 *
 * Sem `addressLookup`, o CEP é um campo comum.
 *
 * @param {(field: string) => void} [onFieldBlur] chamado ao sair de um campo
 *   de texto; o cadastro grava o rascunho nesse momento (SPEC-041).
 * @param {object} [fieldHints] dica de cada campo ao revisar sobre a versão
 *   atual (HIST 12.25): `{ [campo]: { hint, hintTone } }`.
 */
export default function PropertyAddressStep({
  values,
  errors,
  options,
  onChange,
  isEditing,
  notice,
  addressLookup,
  fieldHints,
  onFieldBlur,
}) {
  const { width, fontScale } = useWindowDimensions();
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.FRAME;
  const lookupState = addressLookup?.lookupState ?? ADDRESS_LOOKUP_STATE.IDLE;
  const isLookingUp = lookupState === ADDRESS_LOOKUP_STATE.LOADING;
  const isNotFound = lookupState === ADDRESS_LOOKUP_STATE.NOT_FOUND;
  const isUnavailable = lookupState === ADDRESS_LOOKUP_STATE.UNAVAILABLE;
  // Com a consulta, o CEP incompleto já aparece como erro (seção 5.2.1).
  const isIncomplete = Boolean(addressLookup) && isZipCodeIncomplete(values.zipCode);
  let zipCodeNotice;
  if (isIncomplete) zipCodeNotice = PROPERTY_FIELD_MESSAGES.zipCode;
  else if (isNotFound) zipCodeNotice = ZIP_CODE_NOT_FOUND_MESSAGE;
  else if (isUnavailable) zipCodeNotice = ZIP_CODE_UNAVAILABLE_MESSAGE;
  const isLocked = (field) => addressLookup?.lockedFields.includes(field) ?? false;
  const fitsSideBySide = (minWidth) => !isEditing && width >= minWidth * fontScale;
  const isStateBesideCity = fitsSideBySide(STATE_AND_CITY_MIN_WIDTH);
  const isNumberBesideComplement = fitsSideBySide(NUMBER_AND_COMPLEMENT_MIN_WIDTH);

  function changeZipCode(value) {
    const masked = maskZipCode(value);

    if (addressLookup) addressLookup.changeZipCode(masked, onChange);
    else onChange("zipCode", masked);
  }

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing
          ? "O endereço só é buscado de novo se você mudar o CEP."
          : "Digite o CEP e preenchemos o endereço para você."
      }
      title="Endereço"
    >
      {notice ? (
        <InlineNotice
          appearance={isEditing ? NOTICE_APPEARANCES.DEFAULT : NOTICE_APPEARANCES.FRAME}
          message={notice}
        />
      ) : null}

      {isEditing && values.addressReference ? (
        <InlineAlert
          description={formatAddressReference(values.addressReference)}
          title={ADDRESS_REFERENCE_TITLE}
          tone={ALERT_TONES.INFO}
        />
      ) : null}

      <TextField
        appearance={appearance}
        error={errors.zipCode ?? zipCodeNotice}
        errorTone={errors.zipCode || isIncomplete ? "error" : "warning"}
        {...fieldHints?.zipCode}
        // A consulta do CEP em andamento vale sobre a dica da revisão.
        {...(LOOKUP_HINTS[lookupState]
          ? { hint: LOOKUP_HINTS[lookupState], hintTone: LOOKUP_HINT_TONES[lookupState] }
          : null)}
        keyboardType="number-pad"
        label="CEP"
        onBlur={() => onFieldBlur?.("zipCode")}
        onChangeText={changeZipCode}
        placeholder="Ex.: 80420-100"
        value={values.zipCode}
      />

      {/* Esmaecidos e sem toque enquanto a consulta não volta. */}
      <View
        pointerEvents={isLookingUp ? "none" : "auto"}
        style={[styles.fields, isLookingUp && styles.dimmed]}
      >
        <View style={isStateBesideCity ? styles.pair : styles.fields}>
          <View style={isStateBesideCity && styles.half}>
            {isLocked("stateCode") ? (
              <TextField
                appearance={appearance}
                error={errors.stateCode}
                label="Estado"
                locked
                value={getStateName(options.states, values.stateCode)}
              />
            ) : (
              <HintedField {...fieldHints?.stateCode}>
                <SelectField
                  appearance={appearance}
                  error={errors.stateCode}
                  label="Estado"
                  onChange={(value) => onChange("stateCode", value)}
                  options={getStateNameOptions(options.states)}
                  placeholder="Selecione"
                  value={values.stateCode}
                  wrapValue
                />
              </HintedField>
            )}
          </View>

          <TextField
            appearance={appearance}
            autoCapitalize="words"
            error={errors.city}
            label="Cidade"
            onBlur={() => onFieldBlur?.("city")}
            locked={isLocked("city")}
            onChangeText={(value) => onChange("city", value)}
            placeholder="Ex.: Curitiba"
            style={isStateBesideCity && styles.half}
            value={values.city}
            {...fieldHints?.city}
          />
        </View>

        <TextField
          appearance={appearance}
          error={errors.street}
          label="Logradouro"
          onBlur={() => onFieldBlur?.("street")}
          locked={isLocked("street")}
          onChangeText={(value) => onChange("street", value)}
          placeholder="Ex.: Rua Bento Viana"
          value={values.street}
          {...fieldHints?.street}
        />

        <View style={isNumberBesideComplement ? styles.pair : styles.fields}>
          <TextField
            appearance={appearance}
            error={errors.number}
            label="Número"
            onBlur={() => onFieldBlur?.("number")}
            onChangeText={(value) => onChange("number", value)}
            optional
            placeholder="Ex.: 1200"
            style={isNumberBesideComplement && { width: NUMBER_FIELD_WIDTH * fontScale }}
            value={values.number}
            {...fieldHints?.number}
          />

          <TextField
            appearance={appearance}
            error={errors.complement}
            label="Complemento"
            onBlur={() => onFieldBlur?.("complement")}
            onChangeText={(value) => onChange("complement", value)}
            optional
            placeholder="Ex.: Bloco B, sala 2"
            style={isNumberBesideComplement && styles.half}
            value={values.complement}
            {...fieldHints?.complement}
          />
        </View>

        <TextField
          appearance={appearance}
          error={errors.district}
          label="Bairro"
          onBlur={() => onFieldBlur?.("district")}
          locked={isLocked("district")}
          onChangeText={(value) => onChange("district", value)}
          optional
          placeholder="Ex.: Batel"
          value={values.district}
          {...fieldHints?.district}
        />
      </View>
    </FormSection>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 16 },
  pair: { flexDirection: "row", alignItems: "flex-start", gap: 10 },
  half: { flex: 1, minWidth: 0 },
  dimmed: { opacity: 0.55 },
});
