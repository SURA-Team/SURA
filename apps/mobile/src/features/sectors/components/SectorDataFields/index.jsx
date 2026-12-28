import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";

/**
 * Nome e tipo do setor (SET 02.1, 02.5, 02.7 e 04.1). O código interno não é
 * campo: é gerado pelo sistema e não aparece (RN-ORG-66).
 */
export default function SectorDataFields({
  values,
  errors,
  typeOptions,
  onChange,
  isEditing,
  notice,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing
          ? "Atualize o nome e o tipo do setor."
          : "Preencha as informações básicas do setor."
      }
      title="Dados do setor"
    >
      {notice ? <InlineNotice message={notice} /> : null}

      <TextField
        appearance={appearance}
        autoCapitalize="sentences"
        error={errors.name}
        label="Nome do setor"
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Financeiro"
        value={values.name}
      />

      <SelectField
        appearance={appearance}
        error={errors.type}
        label="Tipo do setor"
        onChange={(value) => onChange("type", value)}
        options={typeOptions}
        placeholder="Selecione o tipo"
        value={values.type}
      />
    </FormSection>
  );
}
