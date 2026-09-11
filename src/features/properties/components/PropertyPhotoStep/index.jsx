import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import PropertyFormCard from "@/features/properties/components/PropertyFormCard";
import PropertyFormField from "@/features/properties/components/PropertyFormField";
import PropertyPhotoPicker from "@/features/properties/components/PropertyPhotoPicker";
import { PHOTO_DESCRIPTION_MAX_LENGTH } from "@/features/properties/property-form-model";
import { colors, fontVariants, typography } from "@/theme";

const PHOTO_GUIDELINES = [
  "Use JPG ou PNG de até 5 MB",
  "Prefira formato horizontal",
  "Evite textos dentro da imagem",
];

export default function PropertyPhotoStep({ values, errors, onChange }) {
  return (
    <PropertyFormCard
      description="Adicione uma imagem para identificar a propriedade."
      title="Foto da propriedade"
    >
      <PropertyPhotoPicker
        onChange={(photo) => onChange("photo", photo)}
        photo={values.photo}
      />

      <PropertyFormField
        error={errors.photoDescription}
        hint={`Até ${PHOTO_DESCRIPTION_MAX_LENGTH} caracteres, será utilizado como alt text`}
        label="Descrição da foto"
        maxLength={PHOTO_DESCRIPTION_MAX_LENGTH}
        onChangeText={(value) => onChange("photoDescription", value)}
        placeholder="Ex.: Fachada principal da propriedade"
        value={values.photoDescription}
      />

      <View style={styles.guidelines}>
        <Text style={styles.guidelinesTitle}>Orientações da imagem</Text>
        {PHOTO_GUIDELINES.map((guideline) => (
          <View key={guideline} style={styles.guideline}>
            <Icon color={colors.brand.primary} name="check" size={12} />
            <Text style={styles.guidelineText}>{guideline}</Text>
          </View>
        ))}
      </View>
    </PropertyFormCard>
  );
}

const styles = StyleSheet.create({
  guidelines: { gap: 8 },
  guidelinesTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  guideline: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  guidelineText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    fontSize: 13,
    flex: 1,
    color: colors.text.secondary,
  },
});
