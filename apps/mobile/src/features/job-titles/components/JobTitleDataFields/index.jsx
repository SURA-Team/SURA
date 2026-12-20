import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Chip from "@/components/ui/Chip";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import OptionSheet, { OPTION_SHEET_APPEARANCES } from "@/components/ui/OptionSheet";
import TextField, {
  FIELD_APPEARANCES,
  fieldStyles,
  frameFieldStyles,
} from "@/components/ui/TextField";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import { colors, fontVariants, typography } from "@/theme";

export const JOB_TITLE_ROLES_LABEL = "Perfis do cargo";
// Textos do campo vazio e da ajuda do CARG 07.14.
const ROLES_PLACEHOLDER = "Escolha pelo menos um perfil";
const ROLES_HINT = "Os perfis definem o que quem ocupa o cargo pode fazer.";

/**
 * "Perfis do cargo" (CARG 07.14 a 07.16; SPEC-007, D16): o campo abre a folha
 * "Perfis do cargo", de seleção múltipla, com **Confirmar (N)**, e mostra os
 * escolhidos em chips. As opções já chegam sem o `admin` (`toRoleOptions`).
 */
function JobTitleRolesField({ options, values, error, onChange }) {
  const [isOpen, setIsOpen] = useState(false);
  const chosen = options.filter((option) => values.includes(option.value));
  const summary = chosen.map((option) => option.label).join(", ");

  return (
    <View style={styles.rolesField}>
      <Text style={[fieldStyles.label, frameFieldStyles.label]}>{JOB_TITLE_ROLES_LABEL}</Text>
      <Pressable
        accessibilityHint="Abre a lista de perfis"
        accessibilityLabel={JOB_TITLE_ROLES_LABEL}
        accessibilityRole="button"
        accessibilityState={{ expanded: isOpen, invalid: Boolean(error) }}
        accessibilityValue={{ text: summary || ROLES_PLACEHOLDER }}
        onPress={() => setIsOpen(true)}
        // Uma linha de 42, ou 44 com a borda de erro, que só soma à altura
        // (CARG 07.14 e 07.19); a área de toque passa de 44 pelo hitSlop.
        hitSlop={1}
        style={({ pressed }) => [
          fieldStyles.input,
          styles.rolesTrigger,
          error && frameFieldStyles.inputError,
          pressed && styles.pressed,
        ]}
      >
        {chosen.length > 0 ? (
          <View style={styles.chips}>
            {chosen.map((option) => (
              <Chip
                key={option.value}
                label={option.label}
                style={jobTitleTagStyles.roleChipSmall}
                textStyle={jobTitleTagStyles.roleChipSmallText}
              />
            ))}
          </View>
        ) : (
          <Text style={styles.placeholder}>{ROLES_PLACEHOLDER}</Text>
        )}
        <Icon color={colors.palette.grey[500]} name="chevron-down" size={16} />
      </Pressable>
      {error ? (
        <FieldError message={error} tone={FIELD_ERROR_TONES.FRAME} />
      ) : (
        <Text style={[fieldStyles.hintText, frameFieldStyles.hintText]}>{ROLES_HINT}</Text>
      )}

      {/* CARG 07.15: caixas de seleção num cartão, com "x", subtítulo e a nota
          do Administrador, que não aparece entre as opções. */}
      <OptionSheet
        appearance={OPTION_SHEET_APPEARANCES.CHECKLIST}
        note="O perfil Administrador não pode ser dado a um cargo."
        onClose={() => setIsOpen(false)}
        onConfirm={(nextValues) => {
          onChange(nextValues);
          setIsOpen(false);
        }}
        options={options}
        selectedValues={values}
        subtitle="Escolha um ou mais"
        title={JOB_TITLE_ROLES_LABEL}
        visible={isOpen}
      />
    </View>
  );
}

/**
 * Nome, perfis e descrição do cargo (CARG 07.14 a 07.16 e 04; seção 7.2 da
 * especificação de UX/UI). O código interno não é campo (RN-ORG-109 e
 * RN-ORG-110), e o cargo do catálogo não tem setor (RN-ORG-201).
 *
 * Os perfis só aparecem no cadastro, sem o `admin` (ADR-030), e podem ser
 * vários (SPEC-007, D16). A edição não oferece perfil nem cargo superior: eles
 * ficam no menu Vínculos (TASK-ORG-018). No cadastro, os textos seguem o CARG
 * 07.14; a edição (TASK-ORG-044), sem frame na SPEC-007, mantém os seus.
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
  // O cadastro segue os frames (CARG 07.14 a 07.21); a edição, sem frame,
  // mantém o visual de edição, só com a descrição da seção em cinza.
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.FRAME;

  return (
    <FormSection
      appearance={appearance}
      description={
        isEditing ? "Atualize as informações do cargo." : "Nome, perfis e descrição."
      }
      descriptionStyle={isEditing ? editStyles.description : undefined}
      title="Dados do cargo"
    >
      {notice ? <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={notice} /> : null}

      <TextField
        appearance={appearance}
        autoCapitalize="sentences"
        error={errors.name}
        errorStyle={isEditing ? editStyles.inputError : undefined}
        hint={
          isEditing ? "O nome é único em todo o SURA." : "O nome não pode ser igual ao de outro cargo."
        }
        label="Nome do cargo"
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Recepcionista"
        value={values.name}
      />

      {!isEditing && roleOptions ? (
        <JobTitleRolesField
          error={errors.roles}
          onChange={(nextValues) => onChange("roles", nextValues)}
          options={roleOptions}
          values={values.roles ?? []}
        />
      ) : null}

      <TextField
        appearance={appearance}
        error={errors.description}
        errorStyle={isEditing ? editStyles.inputError : undefined}
        hint={isEditing ? "Opcional." : undefined}
        label={isEditing ? "Descrição do cargo" : "Descrição"}
        labelAside={isEditing ? undefined : "Opcional"}
        multiline
        onChangeText={(value) => onChange("description", value)}
        placeholder={
          isEditing
            ? "Descreva as atividades do cargo"
            : "Ex.: Atende os hóspedes na chegada e na saída"
        }
        value={values.description}
      />
    </FormSection>
  );
}

// Edição de cargo (sem frame): o campo com erro com borda de 2 em
// vermelho-escuro, como já era, e a descrição da seção em cinza.
const editStyles = StyleSheet.create({
  inputError: {
    paddingHorizontal: 13,
    borderWidth: 2,
    borderColor: colors.wireframe.errorText,
    borderRadius: 10,
  },
  description: { color: colors.palette.grey[500] },
});

const styles = StyleSheet.create({
  rolesField: { gap: 6 },
  // CARG 07.14 e 07.16: raio 12, 14 nas laterais e 10 em cima e embaixo; com
  // chips ou com o texto de ajuda, a linha tem 42.
  rolesTrigger: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    height: undefined,
    minHeight: 42,
    paddingVertical: 10,
    borderRadius: 12,
  },
  chips: { flex: 1, flexDirection: "row", flexWrap: "wrap", gap: 8 },
  placeholder: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.72 },
});
