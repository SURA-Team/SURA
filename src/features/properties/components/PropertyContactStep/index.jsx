import { useCallback } from "react";
import AutocompleteField from "@/components/ui/AutocompleteField";
import FormSection from "@/components/ui/FormSection";
import TextField from "@/components/ui/TextField";
import { maskPhone } from "@/features/properties/property-form-model";
import { searchPropertyManagers } from "@/services/properties/properties-service";

export default function PropertyContactStep({ values, errors, onChange }) {
  const searchManagers = useCallback(
    (query) => searchPropertyManagers({ query }),
    [],
  );

  /**
   * O identificador é o que vale; o nome fica para o campo continuar mostrando
   * quem foi escolhido ao voltar para esta etapa.
   *
   * Escolher alguém traz o contato cadastrado dessa pessoa, sobrescrevendo o que
   * estiver nos campos: trocar de responsável troca o contato. Os dois seguem
   * editáveis, para o caso de a unidade atender por outro número.
   *
   * Desfazer a seleção não limpa o contato — cada tecla digitada no nome desfaz
   * a seleção, e apagar o que o usuário acabou de ajustar seria hostil.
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
      description="Adicione o responsável e informações de contato."
      title="Contato e observações"
    >
      <AutocompleteField
        error={errors.managerId}
        hint="Digite o nome e escolha uma sugestão."
        label="Responsável"
        onQueryChange={(query) => onChange("managerQuery", query)}
        onSearch={searchManagers}
        onSelect={handleSelectManager}
        placeholder="Busque pelo nome do responsável"
        query={values.managerQuery}
        selected={
          values.managerId
            ? { id: values.managerId, name: values.managerName }
            : null
        }
      />

      <TextField
        error={errors.phone}
        hint="Vem do cadastro do responsável; pode ser ajustado."
        keyboardType="phone-pad"
        label="Telefone de contato"
        onChangeText={(value) => onChange("phone", maskPhone(value))}
        placeholder="Ex.: (41) 99999-0000"
        value={values.phone}
      />

      <TextField
        autoCapitalize="none"
        error={errors.email}
        hint="Vem do cadastro do responsável; pode ser ajustado."
        keyboardType="email-address"
        label="E-mail"
        onChangeText={(value) => onChange("email", value)}
        placeholder="Ex.: unidade@redeandrade.com.br"
        value={values.email}
      />

      <TextField
        error={errors.notes}
        label="Observações"
        multiline
        onChangeText={(value) => onChange("notes", value)}
        placeholder="Informações adicionais sobre a propriedade..."
        value={values.notes}
      />
    </FormSection>
  );
}
