import { useCallback } from "react";
import AutocompleteField from "@/components/ui/AutocompleteField";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { maskPhone } from "@/features/properties/property-form-model";
import { listPropertyManagers } from "@/services/properties/properties-service";

/**
 * "Contato e responsáveis" no cadastro (PROP 13.01; DEC-082 q1) e "Contato e
 * observações" na edição (PROP 05.32). Observações fica só na edição até a
 * UX/UI dizer onde ele fica no cadastro (SPEC-005, FR-026). A escolha de mais
 * de um responsável, desenhada nesses frames, é da SPEC-013.
 *
 * O frame desenha o responsável como seletor; o contrato o busca no servidor
 * (`listPropertyManagers`, com `query` e `limit`), então o campo é uma busca
 * com sugestões, que mostra a mesma coisa depois da escolha.
 */
export default function PropertyContactStep({
  values,
  errors,
  onChange,
  isEditing,
  notice,
  propertyId,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;
  // Na edição, os candidatos são os desta propriedade; no cadastro, sem
  // `propertyId`, só quem tem a permissão sem escopo (SPEC-020, D7).
  const searchManagers = useCallback(
    (query) => listPropertyManagers({ query, propertyId }).then((result) => result.items),
    [propertyId],
  );

  /**
   * Escolher alguém traz o contato cadastrado dessa pessoa; os dois campos
   * continuam editáveis para o caso de a unidade atender por outro número.
   */
  function handleSelectManager(manager) {
    if (!manager) {
      onChange({ managerId: "", managerName: "" });
      return;
    }

    onChange({
      managerId: manager.id,
      managerName: manager.name,
      phone: maskPhone(manager.phone ?? ""),
      email: manager.email ?? "",
    });
  }

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing
          ? "Responsável e dados de contato."
          : "Quem responde pela propriedade e como falar com ela."
      }
      title={isEditing ? "Contato e observações" : "Contato e responsáveis"}
    >
      {notice ? <InlineNotice message={notice} /> : null}

      <AutocompleteField
        appearance={appearance}
        error={errors.managerId}
        label="Responsável"
        onQueryChange={(query) => onChange("managerQuery", query)}
        onSearch={searchManagers}
        onSelect={handleSelectManager}
        placeholder="Selecione o responsável"
        query={values.managerQuery}
        selected={
          values.managerId ? { id: values.managerId, name: values.managerName } : null
        }
      />

      <TextField
        appearance={appearance}
        error={errors.phone}
        keyboardType="phone-pad"
        label="Telefone de contato"
        optional
        onChangeText={(value) => onChange("phone", maskPhone(value))}
        placeholder="Ex.: (41) 99999-0000"
        value={values.phone}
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
        />
      ) : null}
    </FormSection>
  );
}
