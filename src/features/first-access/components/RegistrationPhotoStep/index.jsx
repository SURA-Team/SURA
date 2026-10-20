import { Image } from "expo-image";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import { describePhotoFile } from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

export const PHOTO_STATE = Object.freeze({
  EMPTY: "empty",
  TOO_LARGE: "too-large",
  UPLOADING: "uploading",
  VERIFYING: "verifying",
  REJECTED: "rejected",
  UPLOAD_FAILED: "upload-failed",
});

/**
 * Etapa "Perfil" (seção 8.2): a foto é opcional. Os estados seguem os frames
 * USR 03.5 a 03.10; a verificação do conteúdo é assíncrona (ADR-023), então a
 * foto "em verificação" não impede seguir.
 */
export default function RegistrationPhotoStep({
  photo,
  photoState,
  errorMessage,
  onPick,
  onRemove,
  onContinue,
  onSkip,
}) {
  const hasPhoto = Boolean(photo) && photoState !== PHOTO_STATE.TOO_LARGE;
  const isRejected = photoState === PHOTO_STATE.REJECTED;
  const isUploading = photoState === PHOTO_STATE.UPLOADING;
  const canContinue = hasPhoto && !isRejected && !isUploading;
  const showPhoto = hasPhoto && !isRejected;

  return (
    <View style={styles.container}>
      <View style={styles.avatarArea}>
        <View
          accessibilityLabel={showPhoto ? "Foto de perfil escolhida" : "Sem foto de perfil"}
          style={[styles.avatar, !showPhoto && styles.avatarEmpty]}
        >
          {showPhoto ? (
            <Image contentFit="cover" source={{ uri: photo.uri }} style={styles.avatarImage} />
          ) : (
            <Icon color={colors.brand.primary} name="upload" size={30} />
          )}
        </View>
        {showPhoto ? (
          <Text style={styles.fileInfo}>{describePhotoFile(photo)}</Text>
        ) : (
          <Text style={styles.hint}>JPG ou PNG de até 10 MB.</Text>
        )}
      </View>

      {photoState === PHOTO_STATE.TOO_LARGE ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {errorMessage}
        </Text>
      ) : null}

      {photoState === PHOTO_STATE.VERIFYING ? (
        <InlineAlert
          description="A análise leva poucos minutos. Avisaremos quando terminar."
          title="Foto em verificação. Você já pode continuar."
          tone={ALERT_TONES.INFO}
        />
      ) : null}

      {isRejected ? (
        <InlineAlert
          description="Escolha outra imagem (JPG ou PNG, até 10 MB)."
          title="Foto recusada na verificação. Envie outra foto."
          tone={ALERT_TONES.DANGER}
        />
      ) : null}

      {photoState === PHOTO_STATE.UPLOAD_FAILED ? (
        <InlineAlert
          description="Verifique sua conexão e tente de novo, ou siga sem foto."
          title="Não foi possível enviar a foto"
          tone={ALERT_TONES.DANGER}
        />
      ) : null}

      {hasPhoto && !isRejected ? (
        <View style={styles.row}>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isUploading}
            label="Trocar foto"
            onPress={onPick}
            size={BUTTON_SIZES.LARGE}
            style={styles.rowButton}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isUploading}
            label="Remover"
            onPress={onRemove}
            size={BUTTON_SIZES.LARGE}
            style={[styles.rowButton, styles.removeButton]}
            textStyle={styles.removeText}
          />
        </View>
      ) : (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={
            photoState === PHOTO_STATE.TOO_LARGE || isRejected ? "Escolher outra foto" : "Escolher foto"
          }
          onPress={onPick}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
      )}

      <Button
        disabled={!canContinue}
        label={isUploading ? "Enviando foto…" : "Continuar"}
        onPress={onContinue}
        size={BUTTON_SIZES.LARGE}
        style={styles.button}
      />

      {!hasPhoto || isRejected ? (
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label={isRejected ? "Continuar sem foto" : "Pular por agora"}
          onPress={onSkip}
          size={BUTTON_SIZES.MEDIUM}
        />
      ) : null}
    </View>
  );
}

const AVATAR_SIZE = 128;

const styles = StyleSheet.create({
  container: { gap: 16 },
  avatarArea: { alignItems: "center", gap: 12, paddingVertical: 8 },
  avatar: {
    width: AVATAR_SIZE,
    height: AVATAR_SIZE,
    overflow: "hidden",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: AVATAR_SIZE / 2,
    backgroundColor: colors.surface.tint,
  },
  avatarEmpty: { borderWidth: 1.5, borderStyle: "dashed", borderColor: colors.border.violet },
  avatarImage: { width: "100%", height: "100%" },
  hint: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
  },
  fileInfo: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.text.input,
  },
  errorText: {
    ...typography.p,
    ...fontVariants.montserrat.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
  row: { flexDirection: "row", gap: 12 },
  rowButton: { flex: 1, borderRadius: 14 },
  removeButton: { borderColor: colors.status.dangerBorder },
  removeText: { color: colors.status.danger },
  button: { borderRadius: 14 },
});
