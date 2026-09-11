import { Image } from "expo-image";
import * as ImagePicker from "expo-image-picker";
import { useState } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

// Mesmo limite anunciado nas orientações da imagem, logo abaixo do seletor.
const MAX_PHOTO_BYTES = 5 * 1024 * 1024;

const PICKER_OPTIONS = {
  mediaTypes: ["images"],
  allowsEditing: true,
  aspect: [4, 3],
  quality: 0.8,
};

export default function PropertyPhotoPicker({ photo, onChange }) {
  const [isSourceModalVisible, setIsSourceModalVisible] = useState(false);
  const [pickerError, setPickerError] = useState("");
  const insets = useSafeAreaInsets();

  async function pickFrom(source) {
    setIsSourceModalVisible(false);
    setPickerError("");

    try {
      const permission =
        source === "camera"
          ? await ImagePicker.requestCameraPermissionsAsync()
          : await ImagePicker.requestMediaLibraryPermissionsAsync();

      if (!permission.granted) {
        setPickerError(
          source === "camera"
            ? "Permita o acesso à câmera nas configurações do aparelho para tirar a foto."
            : "Permita o acesso às fotos nas configurações do aparelho para escolher a imagem.",
        );
        return;
      }

      const result =
        source === "camera"
          ? await ImagePicker.launchCameraAsync(PICKER_OPTIONS)
          : await ImagePicker.launchImageLibraryAsync(PICKER_OPTIONS);

      if (result.canceled) return;

      const [asset] = result.assets ?? [];
      if (!asset) return;

      if (asset.fileSize && asset.fileSize > MAX_PHOTO_BYTES) {
        setPickerError("A imagem deve ter no máximo 5 MB. Escolha outra foto.");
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
      setPickerError("Não foi possível abrir a foto. Tente novamente.");
    }
  }

  function removePhoto() {
    setPickerError("");
    onChange(null);
  }

  return (
    <View style={styles.container}>
      <Pressable
        accessibilityHint="Abre as opções de câmera e galeria"
        accessibilityLabel={photo ? "Trocar a foto da propriedade" : "Adicione uma foto"}
        accessibilityRole="button"
        onPress={() => setIsSourceModalVisible(true)}
        style={({ pressed }) => [styles.dropZone, pressed && styles.pressed]}
      >
        {photo ? (
          <Image
            accessibilityIgnoresInvertColors
            contentFit="cover"
            source={{ uri: photo.uri }}
            style={styles.preview}
          />
        ) : (
          <>
            <Icon color={colors.brand.primary} name="upload" size={24} />
            <Text style={styles.dropZoneTitle}>Adicione uma foto</Text>
            <Text style={styles.dropZoneHint}>
              Toque para selecionar ou tirar uma foto
            </Text>
          </>
        )}
      </Pressable>

      <Button
        buttonStyle={BUTTON_STYLES.OUTLINE}
        label={photo ? "Trocar foto" : "Selecionar foto"}
        onPress={() => setIsSourceModalVisible(true)}
        size={BUTTON_SIZES.LARGE}
        style={styles.selectButton}
      />

      {photo ? (
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          label="Remover foto"
          onPress={removePhoto}
          size={BUTTON_SIZES.SMALL}
        />
      ) : null}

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
          accessibilityLabel="Fechar opções de foto"
          onPress={() => setIsSourceModalVisible(false)}
          style={styles.overlay}
        >
          {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
          <Pressable
            onPress={() => {}}
            style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
          >
            <View style={styles.handle} />
            <Text style={styles.sheetTitle}>Foto da propriedade</Text>

            <Button
              label="Tirar foto"
              onPress={() => pickFrom("camera")}
              size={BUTTON_SIZES.LARGE}
              style={styles.sheetButton}
            />
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Escolher da galeria"
              onPress={() => pickFrom("library")}
              size={BUTTON_SIZES.LARGE}
              style={styles.sheetButton}
            />
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label="Cancelar"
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
  selectButton: { borderRadius: 8 },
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
