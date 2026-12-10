import CheckboxGroup from "@/components/ui/CheckboxGroup";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";

/**
 * Nome, perfis e descrição do cargo (CARG 02.1, 02.5, 02.7 e 04; seção 7.2 da
 * especificação de UX/UI). O código interno não é campo (RN-ORG-109 e
 * RN-ORG-110), e o cargo do catálogo não tem setor (RN-ORG-201).
 *
 * O perfil só aparece no cadastro, sem o `admin` (ADR-030), e é um só, como em
 * Vínculos → Cargos, por decisão de Eduardo Kipper de 2026-10-22 para o MVP. A
 * edição não oferece perfil nem cargo superior: eles ficam no menu Vínculos
 * (TASK-ORG-018). O campo ainda não tem frame (TASK-UX-015) e fica entre o nome
 * e a descrição. No cadastro, o subtítulo e os exemplos seguem o VINC 07.3; a
 * edição (TASK-ORG-044) mantém os seus.
 *
 * @param {{ label: string, value: string, description?: string }[]} [roleOptions]
 *   perfis oferecidos no cadastro. Sem eles, o campo não aparece.
 */
export default function JobTitleDataFields({
  values,
  errors,
  onChange,
  isEditing,
  notice,
  roleOptions,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;

  // Um perfil só, guardado como lista de um item, o formato de `replaceJobTitleRoles`.
  function chooseRole(code) {
    onChange("roles", [code]);
  }

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing ? "Atualize as informações do cargo." : "Informe o nome e a descrição do cargo."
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
        placeholder={isEditing ? "Ex.: Recepcionista" : "Ex.: Coordenador de Operações"}
        value={values.name}
      />

      {!isEditing && roleOptions ? (
        <CheckboxGroup
          error={errors.roles}
          label="Perfil do cargo"
          onToggle={chooseRole}
          options={roleOptions}
          single
          values={values.roles ?? []}
        />
      ) : null}

      <TextField
        appearance={appearance}
        error={errors.description}
        hint="Opcional."
        label="Descrição do cargo"
        multiline
        onChangeText={(value) => onChange("description", value)}
        placeholder={
          isEditing ? "Descreva as atividades do cargo" : "Descreva o propósito deste cargo"
        }
        value={values.description}
      />
    </FormSection>
  );
}
