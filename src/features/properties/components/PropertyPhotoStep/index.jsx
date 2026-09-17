import { StyleSheet, Text, View } from "react-native";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import ImagePickerField from "@/components/ui/ImagePickerField";
import TextField from "@/components/ui/TextField";
import { PHOTO_DESCRIPTION_MAX_LENGTH } from "@/features/properties/property-form-model";
import { getPropertyImageSource } from "@/features/properties/property-images";
import { colors, fontVariants, typography } from "@/theme";

const PHOTO_MAX_BYTES = 5 * 1024 * 1024;

// Anunciadas abaixo do seletor. O limite de tamanho precisa bater com o que o
// `ImagePickerField` recusa, então os dois saem da mesma constante.
const PHOTO_GUIDELINES = [
  `Use JPG ou PNG de até ${PHOTO_MAX_BYTES / 1024 / 1024} MB`,
  "Prefira formato horizontal",
  "Evite textos dentro da imagem",
];

export default function PropertyPhotoStep({
  values,
  errors,
  isEditing,
  onChange,
}) {
  // A foto que já estava gravada não é um arquivo escolhido agora: ela pode vir
  // de um asset do próprio aplicativo, então quem sabe resolvê-la é a
  // propriedade, não o seletor.
  const isCurrentPhoto = Boolean(values.photo?.isCurrent);
  const currentPhotoSource = isCurrentPhoto
    ? getPropertyImageSource({
        photoKey: values.photo.key,
        photoUri: values.photo.uri,
      })
    : null;
  const replaceLabel = isEditing ? "Substituir foto" : "Trocar foto";

  return (
    <FormSection
      description={
        isEditing
          ? "Substitua ou remova a imagem que identifica a propriedade."
          : "Adicione uma imagem para identificar a propriedade."
      }
      title="Foto da propriedade"
    >
      <ImagePickerField
        accessibilityLabel={
          values.photo
            ? `${replaceLabel} da propriedade`
            : "Adicione uma foto"
        }
        badgeLabel={isCurrentPhoto ? "Foto atual" : null}
        dismissLabel="Fechar opções de foto"
        emptyTitle="Adicione uma foto"
        genericErrorMessage="Não foi possível abrir a foto. Tente novamente."
        image={values.photo}
        imageSource={currentPhotoSource}
        inlineActions={isEditing}
        maxBytes={PHOTO_MAX_BYTES}
        onChange={(photo) => onChange("photo", photo)}
        removeLabel="Remover foto"
        replaceLabel={replaceLabel}
        selectLabel="Selecionar foto"
        sheetTitle="Foto da propriedade"
        sizeErrorMessage="A imagem deve ter no máximo 5 MB. Escolha outra foto."
      />

      <TextField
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
    </FormSection>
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
