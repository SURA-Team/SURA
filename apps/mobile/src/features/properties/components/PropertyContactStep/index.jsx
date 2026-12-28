import { useCallback } from "react";
import FormSection from "@/components/ui/FormSection";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import TextField, { FIELD_APPEARANCES, HintedField } from "@/components/ui/TextField";
import PropertyManagersField from "@/features/properties/components/PropertyManagersField";
import { maskPhone } from "@/features/properties/property-form-model";
import { listPropertyManagers, PROPERTY_STATUS } from "@/services/properties/properties-service";

/**
 * Contato e responsáveis (PROP 13.01 a 13.06 no cadastro e PROP 13.11 na
 * edição, página SPEC 013 do Figma). Observações fica só na edição (PROP
 * 05.32) até a UX/UI dizer onde ele fica no cadastro (SPEC-005, FR-026).
 *
 * Os responsáveis são uma lista de 1 a 5, com um principal (SPEC-013,
 * `PropertyManagersField`). Os candidatos vêm do servidor
 * (`listPropertyManagers`, com `query` e `limit`). A propriedade inativa fica
 * sem responsáveis (RN-ORG-21): a edição dela não mostra a lista, e eles são
 * escolhidos na reativação.
 *
 * @param {(available: boolean) => void} [onManagersAvailabilityChange] avisa
 *   quando os candidatos não puderam ser carregados (PROP 13.06).
 * @param {object} [fieldHints] dica de cada campo ao revisar sobre a versão
 *   atual (HIST 12.25): `{ [campo]: { hint, hintTone } }`.
 */
export default function PropertyContactStep({
  values,
  errors,
  onChange,
  isEditing,
  notice,
  propertyId,
  onManagersAvailabilityChange,
  fieldHints,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.FRAME;
  const managers = values.managers ?? [];
  const isInactive = values.status === PROPERTY_STATUS.INACTIVE;
  // Na edição, os candidatos são os desta propriedade; no cadastro, sem
  // `propertyId`, só quem tem a permissão sem escopo (SPEC-020, D7).
  const searchManagers = useCallback(
    (query) => listPropertyManagers({ query, propertyId }).then((result) => result.items),
    [propertyId],
  );

  /**
   * O primeiro responsável escolhido, o principal, traz o contato cadastrado
   * dele; os dois campos continuam editáveis para o caso de a unidade atender
   * por outro número.
   */
  function handleManagersChange(nextManagers, added) {
    const first = added?.[0];

    if (first && managers.length === 0) {
      onChange({
        managers: nextManagers,
        phone: maskPhone(first.phone ?? ""),
        email: first.email ?? "",
      });
      return;
    }

    onChange({ managers: nextManagers });
  }

  return (
    <FormSection
      appearance={appearance}
      // Só o cadastro tem a frase abaixo do título (PROP 13.01 e 13.11).
      description={isEditing ? undefined : "Quem responde pela propriedade e como falar com ela."}
      title="Contato e responsáveis"
    >
      {notice ? (
        <InlineNotice
          appearance={isEditing ? NOTICE_APPEARANCES.DEFAULT : NOTICE_APPEARANCES.FRAME}
          message={notice}
        />
      ) : null}

      {isInactive ? null : (
        <HintedField {...fieldHints?.managers}>
          <PropertyManagersField
            error={errors.managers}
            isEditing={isEditing}
            managers={managers}
            onAvailabilityChange={onManagersAvailabilityChange}
            onChange={handleManagersChange}
            onSearch={searchManagers}
            variant={isEditing ? "default" : "frame"}
          />
        </HintedField>
      )}

      <TextField
        appearance={appearance}
        error={errors.phone}
        keyboardType="phone-pad"
        label="Telefone de contato"
        optional
        onChangeText={(value) => onChange("phone", maskPhone(value))}
        placeholder="Ex.: (41) 99999-0000"
        value={values.phone}
        {...fieldHints?.phone}
      />

      <TextField
        appearance={appearance}
        autoCapitalize="none"
        error={errors.email}
        keyboardType="email-address"
        label="E-mail"
        optional
        onChangeText={(value) => onChange("email", value)}
        placeholder="Ex.: unidade@redeandrade.com.br"
        value={values.email}
        {...fieldHints?.email}
      />

      {isEditing ? (
        <TextField
          appearance={appearance}
          error={errors.notes}
          label="Observações"
          multiline
          onChangeText={(value) => onChange("notes", value)}
          optional
          placeholder="Informações adicionais sobre a propriedade..."
          value={values.notes}
          {...fieldHints?.notes}
        />
      ) : null}
    </FormSection>
  );
}
