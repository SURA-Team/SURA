import { StyleSheet, Text } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { maskDocument } from "@/features/properties/property-form-model";
import { getPropertyTypeLabel } from "@/features/properties/property-presentation";
import { PROPERTY_STATUS_LABELS } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Dados básicos (PROP 02.1, 02.5, 02.7 e 04.1).
 *
 * No cadastro, o CNPJ vem primeiro, como no PROP 02.1 revisado (TASK-ORG-030);
 * a edição mantém nome, tipo e CNPJ, nessa ordem.
 *
 * Na edição, o tipo é só leitura (ADR-017). A situação não é escolhida: a
 * propriedade entra como Ativa no cadastro (PROP 02.1), e na edição a situação
 * aparece só para leitura, porque muda apenas por inativar e reativar
 * (PROP 04.1; ADR-037).
 */
export default function PropertyDataStep({
  values,
  errors,
  options,
  onChange,
  isEditing,
  notice,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;
  const documentField = (
    <TextField
      appearance={appearance}
      error={errors.document}
      keyboardType="number-pad"
      label="CNPJ"
      onChangeText={(value) => onChange("document", maskDocument(value))}
      placeholder="Ex.: 10.039.558/0001-64"
      value={values.document}
    />
  );

  return (
    <FormSection
      appearance={appearance}
      description="Preencha as informações cadastrais da propriedade."
      title="Dados básicos"
    >
      {notice ? <InlineNotice message={notice} /> : null}

      {isEditing ? null : documentField}

      <TextField
        appearance={appearance}
        autoCapitalize="words"
        error={errors.name}
        label="Nome da propriedade"
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Rede Andrade Curitiba"
        value={values.name}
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
          hint="A situação muda apenas por Inativar ou Reativar."
          label="Status"
          locked
          value={PROPERTY_STATUS_LABELS[values.status] ?? ""}
        />
      ) : (
        <Text style={styles.statusNote}>A propriedade entra como Ativa.</Text>
      )}
    </FormSection>
  );
}

const styles = StyleSheet.create({
  statusNote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
});
