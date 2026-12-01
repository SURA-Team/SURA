import { useCallback } from "react";
import AutocompleteField from "@/components/ui/AutocompleteField";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { maskPhone } from "@/features/properties/property-form-model";
import { listPropertyManagers } from "@/services/properties/properties-service";

/**
 * Contato e observações (PROP 02.3 e 04.3).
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
  // No cadastro, os opcionais vêm indicados no rótulo (PROP 02.9,
  // TASK-ORG-030; RN-ORG-198, em revisão). A edição fica como está.
  const optional = (label) => (isEditing ? label : `${label} (opcional)`);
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
      description="Adicione o responsável e informações de contato."
      title="Contato e observações"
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
        label={optional("Telefone de contato")}
        onChangeText={(value) => onChange("phone", maskPhone(value))}
        placeholder="Ex.: (41) 99999-0000"
        value={values.phone}
      />

      <TextField
        appearance={appearance}
        autoCapitalize="none"
        error={errors.email}
        keyboardType="email-address"
        label={optional("E-mail")}
        onChangeText={(value) => onChange("email", value)}
        placeholder="Ex.: unidade@redeandrade.com.br"
        value={values.email}
      />

      <TextField
        appearance={appearance}
        error={errors.notes}
        label={optional("Observações")}
        multiline
        onChangeText={(value) => onChange("notes", value)}
        placeholder="Informações adicionais sobre a propriedade..."
        value={values.notes}
      />
    </FormSection>
  );
}
