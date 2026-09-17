import { Image } from "expo-image";
import * as ImagePicker from "expo-image-picker";
import { useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

const DEFAULT_MAX_BYTES = 5 * 1024 * 1024;

/**
 * Escolha de uma imagem pela câmera ou pela galeria, com prévia e remoção.
 *
 * Os textos vêm todos de fora, porque só quem usa sabe o que está sendo
 * ilustrado. Os padrões descrevem uma imagem qualquer.
 *
 * A imagem escolhida é devolvida em `onChange` como
 * `{ uri, fileName, fileSize, width, height }`, e `null` quando removida. O
 * cancelamento do seletor não chama `onChange`: desistir de trocar a imagem
 * deixa a anterior no lugar.
 *
 * @param {number} [maxBytes] tamanho máximo aceito. Arquivos maiores são
 *   recusados com `sizeErrorMessage`, sem virar seleção.
 * @param {[number, number]} [aspect] proporção do recorte.
 * @param {string[]} [mediaTypes] tipos aceitos, no vocabulário do
 *   `expo-image-picker` do SDK 57 (`"images"`, `"videos"`, `"livePhotos"`).
 * @param {*} [imageSource] fonte da prévia, quando a imagem não é um arquivo
 *   recém-escolhido — uma que já estava gravada, por exemplo. Sem ela, a prévia
 *   usa a URI da seleção.
 * @param {string} [badgeLabel] etiqueta sobre a prévia, para dizer o que está
 *   sendo mostrado.
 * @param {boolean} [inlineActions] põe trocar e remover lado a lado, com o
 *   remover em destaque de risco.
 */
export default function ImagePickerField({
  image,
  imageSource,
  badgeLabel,
  inlineActions = false,
  onChange,
  maxBytes = DEFAULT_MAX_BYTES,
  aspect = [4, 3],
  quality = 0.8,
  mediaTypes = ["images"],
  sheetTitle = "Imagem",
  // Rótulo da prévia/área de toque. Sem ele, o próprio texto visível serve.
  accessibilityLabel,
  emptyTitle = "Adicione uma imagem",
  emptyHint = "Toque para selecionar ou tirar uma foto",
  selectLabel = "Selecionar imagem",
  replaceLabel = "Trocar imagem",
  removeLabel = "Remover imagem",
  cameraLabel = "Tirar foto",
  libraryLabel = "Escolher da galeria",
  cancelLabel = "Cancelar",
  // Área fora da folha, que também fecha. Descreve o que fecha, não o botão.
  dismissLabel = "Fechar opções de imagem",
  cameraPermissionMessage = "Permita o acesso à câmera nas configurações do aparelho para tirar a foto.",
  libraryPermissionMessage = "Permita o acesso às fotos nas configurações do aparelho para escolher a imagem.",
  sizeErrorMessage = "A imagem deve ter no máximo 5 MB. Escolha outra.",
  genericErrorMessage = "Não foi possível abrir a imagem. Tente novamente.",
  style,
}) {
  const [isSourceModalVisible, setIsSourceModalVisible] = useState(false);
  const [pickerError, setPickerError] = useState("");
  const insets = useSafeAreaInsets();

  async function pickFrom(source) {
    setIsSourceModalVisible(false);
    setPickerError("");

    const isCamera = source === "camera";
    const pickerOptions = {
      mediaTypes,
      allowsEditing: true,
      aspect,
      quality,
    };

    try {
      const permission = isCamera
        ? await ImagePicker.requestCameraPermissionsAsync()
        : await ImagePicker.requestMediaLibraryPermissionsAsync();

      if (!permission.granted) {
        setPickerError(
          isCamera ? cameraPermissionMessage : libraryPermissionMessage,
        );
        return;
      }

      const result = isCamera
        ? await ImagePicker.launchCameraAsync(pickerOptions)
        : await ImagePicker.launchImageLibraryAsync(pickerOptions);

      if (result.canceled) return;

      const [asset] = result.assets ?? [];
      if (!asset) return;

      if (asset.fileSize && asset.fileSize > maxBytes) {
        setPickerError(sizeErrorMessage);
        return;
      }

      onChange({
        uri: asset.uri,
        fileName: asset.fileName ?? null,
        fileSize: asset.fileSize ?? null,
        width: asset.width,
        height: asset.height,
      });
    } catch {
      setPickerError(genericErrorMessage);
    }
  }

  function removeImage() {
    setPickerError("");
    onChange(null);
  }

  return (
    <View style={[styles.container, style]}>
      <Pressable
        accessibilityHint="Abre as opções de câmera e galeria"
        accessibilityLabel={
          accessibilityLabel ?? (image ? replaceLabel : emptyTitle)
        }
        accessibilityRole="button"
        onPress={() => setIsSourceModalVisible(true)}
        style={({ pressed }) => [styles.dropZone, pressed && styles.pressed]}
      >
        {image ? (
          <>
            <Image
              accessibilityIgnoresInvertColors
              contentFit="cover"
              source={imageSource ?? { uri: image.uri }}
              style={styles.preview}
            />
            {badgeLabel ? (
              <View style={styles.badge}>
                <Text style={styles.badgeText}>{badgeLabel}</Text>
              </View>
            ) : null}
          </>
        ) : (
          <>
            <Icon color={colors.brand.primary} name="upload" size={24} />
            <Text style={styles.dropZoneTitle}>{emptyTitle}</Text>
            <Text style={styles.dropZoneHint}>{emptyHint}</Text>
          </>
        )}
      </Pressable>

      {inlineActions && image ? (
        <View style={styles.inlineActions}>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconLeft="upload"
            iconSize={16}
            label={replaceLabel}
            onPress={() => setIsSourceModalVisible(true)}
            size={BUTTON_SIZES.MEDIUM}
            style={[styles.selectButton, styles.inlineButton]}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconColor={colors.status.danger}
            iconLeft="trash"
            iconSize={16}
            label={removeLabel}
            onPress={removeImage}
            size={BUTTON_SIZES.MEDIUM}
            style={[
              styles.selectButton,
              styles.inlineButton,
              styles.removeButton,
            ]}
            textStyle={styles.removeButtonText}
          />
        </View>
      ) : (
        <>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={image ? replaceLabel : selectLabel}
            onPress={() => setIsSourceModalVisible(true)}
            size={BUTTON_SIZES.LARGE}
            style={styles.selectButton}
          />

          {image ? (
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label={removeLabel}
              onPress={removeImage}
              size={BUTTON_SIZES.SMALL}
            />
          ) : null}
        </>
      )}

      {pickerError ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {pickerError}
        </Text>
      ) : null}

      <Modal
        animationType="fade"
        onRequestClose={() => setIsSourceModalVisible(false)}
        statusBarTranslucent
        transparent
        visible={isSourceModalVisible}
      >
        <Pressable
          accessibilityLabel={dismissLabel}
          onPress={() => setIsSourceModalVisible(false)}
          style={styles.overlay}
        >
          {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
          <Pressable
            onPress={() => {}}
            style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
          >
            <View style={styles.handle} />
            <Text style={styles.sheetTitle}>{sheetTitle}</Text>

            <Button
              label={cameraLabel}
              onPress={() => pickFrom("camera")}
              size={BUTTON_SIZES.LARGE}
              style={styles.sheetButton}
            />
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={libraryLabel}
              onPress={() => pickFrom("library")}
              size={BUTTON_SIZES.LARGE}
              style={styles.sheetButton}
            />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label={cancelLabel}
              onPress={() => setIsSourceModalVisible(false)}
              size={BUTTON_SIZES.LARGE}
              style={styles.sheetButton}
            />
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 10 },
  dropZone: {
    minHeight: 116,
    padding: 16,
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    overflow: "hidden",
    borderRadius: 10,
    backgroundColor: colors.surface.tint,
  },
  pressed: { opacity: 0.8 },
  preview: {
    width: "100%",
    height: 160,
    borderRadius: 8,
  },
  dropZoneTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  dropZoneHint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
    textAlign: "center",
  },
  // A etiqueta encosta no canto da prévia, que tem o mesmo recorte do contêiner.
  badge: {
    position: "absolute",
    top: 24,
    left: 24,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 8,
    backgroundColor: colors.brand.deep,
  },
  badgeText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    fontSize: 12,
    color: colors.text.onBrand,
  },
  selectButton: { borderRadius: 8 },
  inlineActions: { flexDirection: "row", gap: 10 },
  inlineButton: { flex: 1, paddingHorizontal: 8 },
  removeButton: { borderColor: colors.status.dangerBorder },
  removeButtonText: { color: colors.status.danger },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  sheet: {
    paddingHorizontal: 16,
    paddingTop: 10,
    gap: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    marginBottom: 2,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  sheetTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  sheetButton: { borderRadius: 8 },
});
