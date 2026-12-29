import { useEffect, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import FormSection from "@/components/ui/FormSection";
import Icon from "@/components/ui/Icon";
import ImagePickerSheet from "@/components/ui/ImagePickerSheet";
import InlineNotice, { NOTICE_APPEARANCES } from "@/components/ui/InlineNotice";
import PhotoField, { PHOTO_FIELD_MODES } from "@/components/ui/PhotoField";
import TextField, { FIELD_APPEARANCES, FieldHint } from "@/components/ui/TextField";
import {
  cancelPhotoUploads,
  isLatestPhotoUpload,
  lastUploadedPhoto,
  propertyPhotoUploadRequest,
  startPhotoUpload,
} from "@/features/properties/photo-upload-sequence";
import { removePhotoDialog } from "@/features/properties/property-dialogs";
import { PHOTO_DESCRIPTION_MAX_LENGTH } from "@/features/properties/property-form-model";
import {
  PROPERTY_PHOTO_CACHE_POLICY,
  getPhotoSource,
} from "@/features/properties/property-images";
import {
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
  uploadImage,
} from "@/services/files/files-service";
import { colors, fontVariants, typography } from "@/theme";

// Recusas do `createFile` que dizem à pessoa o que trocar (PROP 05.45).
const UPLOAD_ERROR_TITLE = "Não foi possível enviar a foto";
const UPLOAD_FIELD_MESSAGES = Object.freeze({
  sizeBytes: "O arquivo tem mais de 10 MB. Escolha outra foto.",
  contentType: "Use uma imagem JPEG, PNG, WebP ou HEIC.",
});

// Orientações da imagem (PROP 05.33).
const PHOTO_GUIDELINES = [
  "JPEG, PNG, WebP ou HEIC, até 10 MB",
  "Prefira formato horizontal",
  "Evite textos dentro da imagem",
];

/**
 * Foto da propriedade: seção Foto da edição (PROP 05.33 e 05.44 a 05.48) e
 * bloco opcional da etapa "Revisão" do cadastro (PROP 05.52; DEC-082 q1).
 *
 * A foto é enviada ao Serviço de Arquivos assim que é escolhida (ADR-015): o
 * formulário guarda só o `fileId`, que vai como `photoFileId` ao salvar. Com o
 * envio em andamento, a etapa não deixa concluir. Se ele falha, volta a última
 * foto já enviada, com o aviso do erro (PROP 05.45).
 *
 * @param {object} [savedValues] o que está gravado, na edição. Quando muda, o
 *   formulário recomeça, e o aviso da falha sai.
 * @param {object} [fieldHints] dica de cada campo ao revisar sobre a versão
 *   atual (HIST 12.25): `{ [campo]: { hint, hintTone } }`.
 * @param {object} [style] estilo do cartão (`FormSection`), como `titleStyle` e
 *   `descriptionStyle`: na revisão, a foto é um dos blocos (PROP 05.52).
 */
export default function PropertyPhotoStep({
  values,
  errors,
  onChange,
  savedValues,
  isEditing,
  notice,
  title = "Foto da propriedade",
  description = "Adicione uma imagem para identificar a propriedade.",
  optional = false,
  showsGuidelines = true,
  fieldHints,
  style,
  titleStyle,
  descriptionStyle,
}) {
  const [isSheetVisible, setIsSheetVisible] = useState(false);
  const [uploadError, setUploadError] = useState(null);
  const [errorSource, setErrorSource] = useState(savedValues);
  const [removeDialog, setRemoveDialog] = useState(null);
  const photo = values.photo;
  const isUploading = Boolean(photo && !photo.fileId);

  // Enquanto for o mesmo arquivo, a foto fica com o endereço que já carregou. Ao salvar, a
  // resposta traz uma URL nova, ou nenhuma, se o arquivo ainda está em verificação: sem
  // cache, trocar de endereço tiraria a foto da tela até a outra carregar.
  const uploadedPhoto = lastUploadedPhoto(photo);
  const [shownPhoto, setShownPhoto] = useState(uploadedPhoto);
  if (
    uploadedPhoto?.fileId !== shownPhoto?.fileId ||
    (uploadedPhoto?.uri && !shownPhoto?.uri)
  ) {
    setShownPhoto(uploadedPhoto);
  }
  const sourceOf = (item) =>
    getPhotoSource(
      item?.fileId && item.fileId === shownPhoto?.fileId ? shownPhoto.uri : item?.uri,
    );

  // Depois de salvar, "Alterações salvas" não divide a tela com a falha antiga.
  if (savedValues !== errorSource) {
    setErrorSource(savedValues);
    setUploadError(null);
  }

  // A galeria fica aberta por cima da tela, e um envio pode terminar enquanto
  // isso: `handlePick` precisa da foto de agora, e não da de quando ela abriu.
  const photoRef = useRef(photo);
  useEffect(() => {
    photoRef.current = photo;
  }, [photo]);

  async function handlePick(asset) {
    setUploadError(null);

    if (asset.fileSize && asset.fileSize > FILE_MAX_SIZE_BYTES) {
      setUploadError({ title: UPLOAD_ERROR_TITLE, message: "O arquivo tem mais de 10 MB. Escolha outra foto." });
      return;
    }

    if (asset.mimeType && !isAcceptedImageContentType(asset.mimeType)) {
      setUploadError({ title: UPLOAD_ERROR_TITLE, message: "Use uma imagem JPEG, PNG, WebP ou HEIC." });
      return;
    }

    // Trocar de foto no meio de um envio descarta o resultado do anterior.
    const uploadId = startPhotoUpload();
    const previous = lastUploadedPhoto(photoRef.current);
    const picked = { uri: asset.uri, name: asset.fileName, sizeBytes: asset.fileSize };
    onChange("photo", { ...picked, fileId: null, previous });

    try {
      const { fileId } = await uploadImage(propertyPhotoUploadRequest(asset));

      if (isLatestPhotoUpload(uploadId)) onChange("photo", { ...picked, fileId });
    } catch (error) {
      if (!isLatestPhotoUpload(uploadId)) return;

      onChange("photo", previous);
      setUploadError({
        title: UPLOAD_ERROR_TITLE,
        message: UPLOAD_FIELD_MESSAGES[error?.details?.field] ??
          "Não foi possível enviar a foto. Tente novamente.",
      });
    }
  }

  function removePhoto() {
    cancelPhotoUploads();
    setUploadError(null);
    onChange({ photo: null, photoDescription: "" });
  }

  const fieldPhoto = photo
    ? {
        source: sourceOf(photo),
        previousSource: sourceOf(photo.previous),
        cachePolicy: PROPERTY_PHOTO_CACHE_POLICY,
        name: photo.name,
        sizeBytes: photo.sizeBytes,
        isCurrent: photo.isCurrent,
      }
    : null;
  // Na edição sem foto, a descrição some (PROP 04.9): ela descreve a foto.
  const showsDescription = !isEditing || Boolean(photo);

  return (
    <FormSection
      appearance={FIELD_APPEARANCES.FRAME}
      description={description}
      descriptionStyle={descriptionStyle}
      optional={optional}
      style={style}
      title={title}
      titleStyle={titleStyle}
    >
      {notice ? (
        <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={notice} />
      ) : null}

      <PhotoField
        description={values.photoDescription}
        error={uploadError}
        isUploading={isUploading}
        mode={isEditing ? PHOTO_FIELD_MODES.EDIT : PHOTO_FIELD_MODES.CREATE}
        onPick={() => setIsSheetVisible(true)}
        onRemove={() =>
          isEditing ? setRemoveDialog(removePhotoDialog(removePhoto)) : removePhoto()
        }
        photo={fieldPhoto}
      />
      <FieldError
        message={errors.photo}
        tone={FIELD_ERROR_TONES.FRAME}
      />
      {fieldHints?.photo ? (
        <FieldHint
          appearance={FIELD_APPEARANCES.FRAME}
          hint={fieldHints.photo.hint}
          tone={fieldHints.photo.hintTone}
        />
      ) : null}

      {showsDescription ? (
        <TextField
          appearance={FIELD_APPEARANCES.FRAME}
          error={errors.photoDescription}
          hint="Até 500 caracteres. Descreva a foto para quem usa leitor de tela."
          label="Descrição da foto"
          maxLength={PHOTO_DESCRIPTION_MAX_LENGTH}
          onChangeText={(value) => onChange("photoDescription", value)}
          placeholder="Ex.: Fachada principal da propriedade"
          value={values.photoDescription}
          {...fieldHints?.photoDescription}
        />
      ) : null}

      {showsGuidelines ? (
        <View style={styles.guidelines}>
          <Text style={styles.guidelinesTitle}>Orientações da imagem</Text>
          <View style={styles.guidelineList}>
            {PHOTO_GUIDELINES.map((guideline) => (
              <View key={guideline} style={styles.guideline}>
                <Icon color={colors.wireframe.acceptedCheck} name="check" size={16} />
                <Text style={styles.guidelineText}>{guideline}</Text>
              </View>
            ))}
          </View>
        </View>
      ) : null}

      <ImagePickerSheet
        dismissLabel="Fechar opções de foto"
        onClose={() => setIsSheetVisible(false)}
        onError={(message) => setUploadError({ title: "Não foi possível abrir a foto", message })}
        onPick={handlePick}
        title="Foto da propriedade"
        visible={isSheetVisible}
      />

      <AppModal
        {...(removeDialog ?? {})}
        onRequestClose={() => setRemoveDialog(null)}
        visible={Boolean(removeDialog)}
      />
    </FormSection>
  );
}

const styles = StyleSheet.create({
  // Valores do PROP 05.33.
  guidelines: { gap: 16 },
  guidelineList: { gap: 8 },
  guidelinesTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  guideline: { flexDirection: "row", alignItems: "center", gap: 8 },
  guidelineText: {
    ...fontVariants.inter.regular,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
  },
});
