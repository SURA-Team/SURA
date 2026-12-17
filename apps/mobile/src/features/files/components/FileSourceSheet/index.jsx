import { useRef } from "react";
import { Modal, Platform, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { FILE_SOURCE_SHEET_TEXTS } from "@/features/files/file-upload-texts";
import { colors, fontVariants, typography } from "@/theme";

/** Origens da escolha de arquivos do envio. */
export const FILE_SOURCES = Object.freeze({
  LIBRARY: "library",
  FILES: "files",
  CAMERA: "camera",
});

const OPTIONS = [
  { source: FILE_SOURCES.LIBRARY, label: FILE_SOURCE_SHEET_TEXTS.library },
  { source: FILE_SOURCES.FILES, label: FILE_SOURCE_SHEET_TEXTS.files },
  { source: FILE_SOURCES.CAMERA, label: FILE_SOURCE_SHEET_TEXTS.camera },
];

/**
 * Folha com a origem dos arquivos do envio: galeria, arquivos do aparelho ou
 * câmera (SPEC-001, T040). No iPhone, o seletor de documentos não mostra as
 * fotos da galeria, por isso a galeria é uma origem à parte. Segue o padrão da
 * folha de imagem da foto da propriedade (`ImagePickerSheet`).
 *
 * A folha só informa a origem; quem a usa abre o seletor. No iOS, um seletor
 * aberto enquanto a folha ainda está fechando não aparece, então a origem só é
 * informada depois do `onDismiss`, que só o iOS chama; no Android, na hora.
 *
 * @param {(source: string) => void} onSelect recebe um dos `FILE_SOURCES`.
 */
export default function FileSourceSheet({ visible, onClose, onSelect }) {
  const insets = useSafeAreaInsets();
  const pendingSourceRef = useRef(null);

  function choose(source) {
    if (Platform.OS === "ios") {
      pendingSourceRef.current = source;
      onClose();
      return;
    }
    onClose();
    onSelect(source);
  }

  function handleDismiss() {
    const source = pendingSourceRef.current;
    pendingSourceRef.current = null;
    if (source) onSelect(source);
  }

  return (
    <Modal
      animationType="fade"
      onDismiss={handleDismiss}
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable
        accessibilityLabel={FILE_SOURCE_SHEET_TEXTS.dismiss}
        onPress={onClose}
        style={styles.overlay}
      >
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
        >
          <View style={styles.handle} />
          <Text accessibilityRole="header" style={styles.title}>
            {FILE_SOURCE_SHEET_TEXTS.title}
          </Text>
          {OPTIONS.map((option) => (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              key={option.source}
              label={option.label}
              onPress={() => choose(option.source)}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
            />
          ))}
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={FILE_SOURCE_SHEET_TEXTS.cancel}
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
  button: { borderRadius: 12 },
});
