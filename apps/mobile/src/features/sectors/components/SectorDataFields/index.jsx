import FormSection from "@/components/ui/FormSection";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";

/**
 * Nome e tipo do setor (SET 06.22 e 06.49). O código interno não é campo: é
 * gerado pelo sistema e não aparece (RN-ORG-66).
 *
 * @param {string} [statusLabel] situação do setor, na edição: aparece travada,
 *   porque só muda em Inativar ou Reativar.
 */
export default function SectorDataFields({
  values,
  errors,
  typeOptions,
  onChange,
  isEditing,
  notice,
  statusLabel,
}) {
  const appearance = FIELD_APPEARANCES.FRAME;

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing
          ? "Nome e tipo do setor. Os cargos do setor são definidos em Vínculos."
          : "Preencha os dados do setor."
      }
      title={isEditing ? "Dados gerais" : "Dados do setor"}
    >
      {notice ? <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={notice} /> : null}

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

      {statusLabel ? (
        <TextField
          appearance={appearance}
          hint="Para mudar a situação, use Inativar ou Reativar."
          label="Situação"
          locked
          value={statusLabel}
        />
      ) : null}
    </FormSection>
  );
}
