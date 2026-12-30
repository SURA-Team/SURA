import { Pressable, StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import { FIELD_APPEARANCES } from "@/components/ui/TextField";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import { composeAddressLine } from "@/features/properties/property-form-model";
import {
  describeManagersLine,
  getPropertyTypeLabel,
  getStateName,
} from "@/features/properties/property-presentation";
import { colors, fontVariants, typography } from "@/theme";

// Etapas que cada bloco reabre em "Alterar" (`PROPERTY_FORM_STEPS`).
const DATA_STEP = 0;
const ADDRESS_STEP = 1;
const CONTACT_STEP = 2;

function ReviewItem({ label, value }) {
  return (
    <View style={styles.item}>
      <Text style={styles.itemLabel}>{label}</Text>
      <Text style={styles.itemValue}>{value}</Text>
    </View>
  );
}

/** Bloco de uma etapa, com "Alterar" para voltar a ela. */
function ReviewBlock({ title, onEdit, items }) {
  return (
    <FormSection
      action={
        <Pressable
          accessibilityLabel={`Alterar ${title}`}
          accessibilityRole="button"
          hitSlop={12}
          onPress={onEdit}
        >
          <Text style={styles.editLink}>Alterar</Text>
        </Pressable>
      }
      appearance={FIELD_APPEARANCES.FRAME}
      style={styles.block}
      title={title}
      titleStyle={styles.blockTitle}
    >
      {items
        .filter((item) => item.value)
        .map((item) => (
          <ReviewItem key={item.label} label={item.label} value={item.value} />
        ))}
    </FormSection>
  );
}

/**
 * Etapa "Revisão" do cadastro (PROP 05.52 e 05.53; DEC-082 q1; SPEC-005,
 * FR-026): um bloco por etapa, cada um com "Alterar", e a foto como bloco
 * opcional, que também pode ser adicionada depois, na edição. Campos opcionais
 * em branco não aparecem no resumo.
 *
 * Responsáveis: a lista da SPEC-013 numa linha, como no PROP 05.52 ("Marina
 * Souza (principal) e Fernanda Rocha").
 */
export default function PropertyReviewStep({
  values,
  errors,
  options,
  onChange,
  onEditStep,
  notice,
}) {
  const typeLabel =
    options?.types?.find((option) => option.value === values.type)?.label ??
    getPropertyTypeLabel(values.type);

  return (
    <FormSection
      appearance={FIELD_APPEARANCES.FRAME}
      description="Confira cada etapa. Toque em Alterar para corrigir."
      title="Revisão"
    >
      {notice ? <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={notice} /> : null}

      <ReviewBlock
        items={[
          { label: "CNPJ", value: values.document },
          { label: "Nome da propriedade", value: values.name },
          { label: "Tipo de propriedade", value: typeLabel },
          { label: "Situação", value: "Começa como Ativa" },
        ]}
        onEdit={() => onEditStep?.(DATA_STEP)}
        title="Dados"
      />

      <ReviewBlock
        items={[
          { label: "CEP", value: values.zipCode },
          { label: "Endereço", value: composeAddressLine(values) },
          {
            label: "Cidade",
            value: [values.city.trim(), getStateName(options?.states, values.stateCode)]
              .filter(Boolean)
              .join(", "),
          },
        ]}
        onEdit={() => onEditStep?.(ADDRESS_STEP)}
        title="Endereço"
      />

      <ReviewBlock
        items={[
          {
            label: "Responsáveis",
            value: describeManagersLine(values.managers),
          },
          { label: "Telefone de contato", value: values.phone },
          { label: "E-mail", value: values.email.trim() },
        ]}
        onEdit={() => onEditStep?.(CONTACT_STEP)}
        title="Contato e responsáveis"
      />

      <PropertyPhotoStep
        description="Adicione uma foto para identificar a propriedade. Você também pode adicionar depois, na edição."
        descriptionStyle={styles.photoDescription}
        errors={errors}
        onChange={onChange}
        optional
        showsGuidelines={false}
        style={styles.block}
        title="Foto"
        titleStyle={styles.blockTitle}
        values={values}
      />
    </FormSection>
  );
}

// Medidas dos blocos do PROP 05.52.
const styles = StyleSheet.create({
  block: { padding: 14, gap: 12, borderRadius: 12 },
  blockTitle: { fontSize: 15, lineHeight: 22 },
  // O cabeçalho do cartão já tem 4 entre o título e o texto; aqui são 12.
  photoDescription: { marginTop: 8, fontSize: 13, lineHeight: 19 },
  item: { gap: 2 },
  itemLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 12,
    lineHeight: 17,
    color: colors.palette.grey[600],
    textTransform: "uppercase",
  },
  itemValue: {
    ...fontVariants.inter.regular,
    fontSize: 15,
    lineHeight: 22,
    color: colors.palette.grey[900],
  },
  editLink: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
