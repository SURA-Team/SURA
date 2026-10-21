import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";

/**
 * Nome e descrição do cargo (CARG 02.1, 02.5, 02.7 e 04). O código interno não
 * é campo (RN-ORG-109 e RN-ORG-110), e o "Setor vinculado" dos frames não
 * existe no cargo do catálogo (RN-ORG-201).
 */
export default function JobTitleDataFields({ values, errors, onChange, isEditing, notice }) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing
          ? "Atualize o nome e a descrição do cargo."
          : "Preencha as informações básicas do cargo."
      }
      title="Dados do cargo"
    >
      {notice ? <InlineNotice message={notice} /> : null}

      <TextField
        appearance={appearance}
        autoCapitalize="sentences"
        error={errors.name}
        hint="O nome é único em todo o SURA."
        label="Nome do cargo"
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Recepcionista"
        value={values.name}
      />

      <TextField
        appearance={appearance}
        error={errors.description}
        hint="Opcional."
        label="Descrição do cargo"
        multiline
        onChangeText={(value) => onChange("description", value)}
        placeholder="Descreva as atividades do cargo"
        value={values.description}
      />
    </FormSection>
  );
}
