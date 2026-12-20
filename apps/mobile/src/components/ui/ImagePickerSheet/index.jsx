import * as ImagePicker from "expo-image-picker";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Folha com "Tirar foto", "Escolher da galeria" e "Cancelar".
 *
 * A imagem escolhida chega em `onPick` como
 * `{ uri, fileName, fileSize, mimeType, width, height }`. Cancelar o seletor do
 * sistema não chama nada. Permissão negada ou falha ao abrir chamam `onError`
 * com a mensagem a mostrar.
 */
export default function ImagePickerSheet({
  visible,
  onClose,
  onPick,
  onError,
  title = "Imagem",
  aspect = [4, 3],
  quality = 0.8,
  cameraLabel = "Tirar foto",
  libraryLabel = "Escolher da galeria",
  cancelLabel = "Cancelar",
  dismissLabel = "Fechar opções de imagem",
  cameraPermissionMessage = "Permita o acesso à câmera nas configurações do aparelho para tirar a foto.",
  libraryPermissionMessage = "Permita o acesso às fotos nas configurações do aparelho para escolher a imagem.",
  genericErrorMessage = "Não foi possível abrir a imagem. Tente novamente.",
}) {
  const insets = useSafeAreaInsets();

  async function pickFrom(source) {
    onClose();

    const isCamera = source === "camera";
    const options = { mediaTypes: ["images"], allowsEditing: true, aspect, quality };

    try {
      const permission = isCamera
        ? await ImagePicker.requestCameraPermissionsAsync()
        : await ImagePicker.requestMediaLibraryPermissionsAsync();

      if (!permission.granted) {
        onError?.(isCamera ? cameraPermissionMessage : libraryPermissionMessage);
        return;
      }

      const result = isCamera
        ? await ImagePicker.launchCameraAsync(options)
        : await ImagePicker.launchImageLibraryAsync(options);

      if (result.canceled) return;

      const [asset] = result.assets ?? [];
      if (!asset) return;

      onPick({
        uri: asset.uri,
        fileName: asset.fileName ?? null,
        fileSize: asset.fileSize ?? null,
        mimeType: asset.mimeType ?? null,
        width: asset.width,
        height: asset.height,
      });
    } catch {
      onError?.(genericErrorMessage);
    }
  }

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable accessibilityLabel={dismissLabel} onPress={onClose} style={styles.overlay}>
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
        >
          <View style={styles.handle} />
          <Text style={styles.title}>{title}</Text>
          <Button
            label={cameraLabel}
            onPress={() => pickFrom("camera")}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={libraryLabel}
            onPress={() => pickFrom("library")}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={cancelLabel}
            onPress={onClose}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
          />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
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
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  button: { borderRadius: 8 },
});
