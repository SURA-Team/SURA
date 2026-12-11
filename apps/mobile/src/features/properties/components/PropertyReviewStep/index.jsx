import { Pressable, StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import PropertyPhotoStep from "@/features/properties/components/PropertyPhotoStep";
import { composeAddressLine } from "@/features/properties/property-form-model";
import {
  formatManagerName,
  getPropertyTypeLabel,
  sortManagersForDisplay,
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
          hitSlop={8}
          onPress={onEdit}
        >
          <Text style={styles.editLink}>Alterar</Text>
        </Pressable>
      }
      style={styles.block}
      title={title}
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
 * Responsáveis: os nomes da lista da SPEC-013, com o principal primeiro e
 * separados por vírgula. Os PROP 05.52 e 05.53 desenham um responsável só, e a
 * lista na Revisão espera a conferência da UX/UI.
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
  const stateLabel =
    options?.states?.find((option) => option.value === values.stateCode)?.label ??
    values.stateCode;

  return (
    <FormSection
      description="Confira cada etapa. Toque em Alterar para corrigir."
      title="Revisão"
    >
      {notice ? <InlineNotice message={notice} /> : null}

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
            value: [values.city.trim(), stateLabel].filter(Boolean).join(", "),
          },
        ]}
        onEdit={() => onEditStep?.(ADDRESS_STEP)}
        title="Endereço"
      />

      <ReviewBlock
        items={[
          {
            label: "Responsáveis",
            value: sortManagersForDisplay(values.managers)
              .map(formatManagerName)
              .join(", "),
          },
          { label: "Telefone de contato", value: values.phone },
          { label: "E-mail", value: values.email.trim() },
        ]}
        onEdit={() => onEditStep?.(CONTACT_STEP)}
        title="Contato e responsáveis"
      />

      <PropertyPhotoStep
        description="Adicione uma foto para identificar a propriedade. Você também pode adicionar depois, na edição."
        errors={errors}
        onChange={onChange}
        optional
        showsGuidelines={false}
        title="Foto"
        values={values}
      />
    </FormSection>
  );
}

const styles = StyleSheet.create({
  block: { shadowOpacity: 0, elevation: 0, gap: 12 },
  item: { gap: 2 },
  itemLabel: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[700],
    textTransform: "uppercase",
  },
  itemValue: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[900],
  },
  editLink: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
