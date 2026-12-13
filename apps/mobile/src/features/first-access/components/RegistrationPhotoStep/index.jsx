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
  // Tipo fora do ADR-015: o mesmo estado "Erro no arquivo" do USR 17.14.
  UNSUPPORTED_TYPE: "unsupported-type",
  UPLOADING: "uploading",
  VERIFYING: "verifying",
  REJECTED: "rejected",
  UPLOAD_FAILED: "upload-failed",
});

/**
 * Rótulo e disponibilidade do botão principal da barra fixa na etapa Perfil
 * (USR 17.12 a 17.16): "Continuar: Revisão", também sem foto; desabilitado com
 * o arquivo acima de 10 MB, com "Pular por agora" disponível (US4, cenário 3;
 * seção 8.2 da especificação de UX/UI, que prevalece sobre o USR 17.14);
 * "Continuar sem foto" com a foto recusada; bloqueado enquanto a foto é enviada.
 * O tipo fora do ADR-015 segue o mesmo "Erro no arquivo" do tamanho.
 */
export function isPhotoFileError(photoState) {
  return photoState === PHOTO_STATE.TOO_LARGE || photoState === PHOTO_STATE.UNSUPPORTED_TYPE;
}

export function getPhotoNextAction(photoState) {
  if (photoState === PHOTO_STATE.UPLOADING) return { label: "Enviando foto…", disabled: true };
  if (isPhotoFileError(photoState)) return { label: "Continuar: Revisão", disabled: true };
  if (photoState === PHOTO_STATE.REJECTED) return { label: "Continuar sem foto", disabled: false };
  return { label: "Continuar: Revisão", disabled: false };
}

/**
 * Etapa "Perfil" (seção 8.2): a foto é opcional. Os estados seguem os frames
 * USR 17.12 a 17.16; a verificação do conteúdo é assíncrona (ADR-023), então a
 * foto "em verificação" não impede seguir. O botão principal fica na barra fixa
 * da tela (`getPhotoNextAction`).
 */
export default function RegistrationPhotoStep({
  photo,
  photoState,
  errorMessage,
  onPick,
  onRemove,
  onSkip,
}) {
  const hasPhoto = Boolean(photo) && !isPhotoFileError(photoState);
  const isRejected = photoState === PHOTO_STATE.REJECTED;
  const isUploading = photoState === PHOTO_STATE.UPLOADING;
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
        ) : photoState === PHOTO_STATE.UNSUPPORTED_TYPE ? null : (
          // Com o tipo recusado, a mesma orientação vem como erro, logo abaixo.
          <Text style={styles.hint}>JPEG, PNG, WebP ou HEIC, até 10 MB.</Text>
        )}
      </View>

      {errorMessage ? (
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
          description="Escolha outra imagem (JPEG, PNG, WebP ou HEIC, até 10 MB)."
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
            label="Remover foto"
            onPress={onRemove}
            size={BUTTON_SIZES.LARGE}
            style={[styles.rowButton, styles.removeButton]}
            textStyle={styles.removeText}
          />
        </View>
      ) : (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={isPhotoFileError(photoState) || isRejected ? "Escolher outra foto" : "Escolher foto"}
          onPress={onPick}
          size={BUTTON_SIZES.LARGE}
          style={styles.button}
        />
      )}

      {/* Com a foto recusada, quem segue sem foto é o botão da barra (17.16). */}
      {!hasPhoto ? (
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label="Pular por agora"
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
