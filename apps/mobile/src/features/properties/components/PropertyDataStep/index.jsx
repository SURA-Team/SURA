import FormSection from "@/components/ui/FormSection";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { SectorInfoNote } from "@/features/properties/components/PropertySectorParts";
import { maskDocument } from "@/features/properties/property-form-model";
import { getPropertyTypeLabel } from "@/features/properties/property-presentation";
import { PROPERTY_STATUS_LABELS } from "@/services/properties/properties-service";

/**
 * "Dados básicos" no cadastro (PROP 05.01 a 05.03) e "Dados gerais" na edição
 * (PROP 05.29, 05.34 e 05.35).
 *
 * No cadastro, o CNPJ vem primeiro; a edição mantém nome, tipo e CNPJ, nessa
 * ordem.
 *
 * Na edição, o tipo é só leitura (ADR-017). A situação não é escolhida: a
 * propriedade começa como Ativa no cadastro, e na edição a situação aparece só
 * para leitura, porque muda apenas por inativar e reativar (ADR-037; SPEC-005,
 * FR-007).
 *
 * @param {(field: string) => void} [onFieldBlur] chamado ao sair de um campo
 *   de texto; o cadastro grava o rascunho nesse momento (SPEC-041).
 * @param {object} [fieldHints] dica de cada campo ao revisar sobre a versão
 *   atual (HIST 12.25): `{ [campo]: { hint, hintTone } }`.
 */
export default function PropertyDataStep({
  values,
  errors,
  options,
  onChange,
  isEditing,
  notice,
  fieldHints,
  onFieldBlur,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.FRAME;
  const documentField = (
    <TextField
      appearance={appearance}
      error={errors.document}
      keyboardType="number-pad"
      label="CNPJ"
      onBlur={() => onFieldBlur?.("document")}
      onChangeText={(value) => onChange("document", maskDocument(value))}
      placeholder="Ex.: 10.039.558/0001-64"
      value={values.document}
      {...fieldHints?.document}
    />
  );

  return (
    <FormSection
      appearance={appearance}
      description="Preencha os dados da propriedade."
      title={isEditing ? "Dados gerais" : "Dados básicos"}
    >
      {notice ? (
        <InlineNotice
          appearance={isEditing ? NOTICE_APPEARANCES.DEFAULT : NOTICE_APPEARANCES.FRAME}
          message={notice}
        />
      ) : null}

      {isEditing ? null : documentField}

      <TextField
        appearance={appearance}
        autoCapitalize="words"
        error={errors.name}
        label="Nome da propriedade"
        onBlur={() => onFieldBlur?.("name")}
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Rede Andrade Curitiba"
        value={values.name}
        {...fieldHints?.name}
      />

      {isEditing ? (
        <TextField
          hint="O tipo não pode ser alterado depois do cadastro."
          label="Tipo de propriedade"
          locked
          value={getPropertyTypeLabel(values.type)}
        />
      ) : (
        <SelectField
          appearance={appearance}
          error={errors.type}
          label="Tipo de propriedade"
          onChange={(value) => onChange("type", value)}
          options={options.types}
          placeholder="Selecione o tipo"
          value={values.type}
        />
      )}

      {isEditing ? documentField : null}

      {isEditing ? (
        <TextField
          hint="Para mudar a situação, use Inativar ou Reativar."
          label="Situação"
          locked
          value={PROPERTY_STATUS_LABELS[values.status] ?? ""}
        />
      ) : (
        <SectorInfoNote message="A propriedade começa como Ativa. Para mudar, use Inativar ou Reativar." />
      )}
    </FormSection>
  );
}
