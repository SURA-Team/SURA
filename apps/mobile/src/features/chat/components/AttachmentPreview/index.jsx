import { Image } from "expo-image";
import { useState } from "react";
import { KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import AlbumPreview from "@/features/chat/components/AlbumPreview";
import { CAPTION_PLACEHOLDER, previewFileLine, previewTitleOf } from "@/features/chat/attachment-model";
import { CHAT_MESSAGE_MAX_LENGTH } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

// Fundo do campo da legenda sobre o fundo escuro (CHAT 29.02); o tom não está
// nas escalas do tema.
const CAPTION_FIELD_BACKGROUND = "#2A2F3C";
const SEND_SIZE = 44;

/**
 * Prévia antes do envio (SPEC-029, T029; CHAT 29.02, uma imagem, e 29.03,
 * álbum): fundo escuro, "Enviar para {nome}", a imagem, o nome e o tamanho, a
 * legenda opcional e o enviar. A legenda é só da imagem (plano, A6).
 *
 * @param {{ visible: boolean, conversationTitle: string, images: { uri: string, name?: string,
 *   sizeBytes?: number }[], onSend: (caption: string) => void, onClose: () => void,
 *   onAddMore?: () => void }} props
 */
export default function AttachmentPreview({ visible, conversationTitle, images = [], onSend, onClose, onAddMore }) {
  const [caption, setCaption] = useState("");
  const [selected, setSelected] = useState(0);
  const isAlbum = images.length > 1;
  const current = images[Math.min(selected, Math.max(0, images.length - 1))];

  function close() {
    setCaption("");
    setSelected(0);
    onClose?.();
  }

  function send() {
    const text = caption;
    setCaption("");
    setSelected(0);
    onSend?.(text);
  }

  return (
    <Modal animationType="fade" onRequestClose={close} statusBarTranslucent visible={visible}>
      <SafeAreaView edges={["top", "bottom"]} style={styles.screen}>
        <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : "height"} style={styles.screenInner}>
        <View style={styles.header}>
          <Pressable
            accessibilityLabel="Fechar"
            accessibilityRole="button"
            hitSlop={10}
            onPress={close}
            style={styles.close}
          >
            <Icon color={colors.text.onBrand} name="x" size={24} />
          </Pressable>
          <Text accessibilityRole="header" numberOfLines={1} style={styles.title}>
            {previewTitleOf(conversationTitle)}
          </Text>
        </View>

        <View style={styles.body}>
          {current ? (
            <Image
              accessibilityLabel={current.name}
              contentFit="cover"
              source={{ uri: current.uri }}
              style={[styles.image, isAlbum ? styles.imageAlbum : styles.imageSingle]}
              testID="attachment-preview-image"
            />
          ) : null}
          {!isAlbum && current ? <Text style={styles.fileLine}>{previewFileLine(current)}</Text> : null}
          {isAlbum ? (
            <AlbumPreview images={images} onAddMore={onAddMore} onSelect={setSelected} selectedIndex={selected} />
          ) : null}
        </View>

        <View style={styles.footer}>
          <TextInput
            accessibilityLabel={CAPTION_PLACEHOLDER}
            maxLength={CHAT_MESSAGE_MAX_LENGTH}
            multiline
            onChangeText={setCaption}
            placeholder={CAPTION_PLACEHOLDER}
            placeholderTextColor={colors.palette.grey[400]}
            style={styles.caption}
            value={caption}
          />
          <Pressable
            accessibilityLabel="Enviar"
            accessibilityRole="button"
            onPress={send}
            style={({ pressed }) => [styles.send, pressed && styles.pressed]}
            testID="attachment-preview-send"
          >
            <Icon color={colors.text.onBrand} name="send" size={20} />
          </Pressable>
        </View>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.palette.grey[900] },
  screenInner: { flex: 1 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  close: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  title: {
    flex: 1,
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  body: { flex: 1, paddingTop: 16, paddingHorizontal: 16, gap: 12 },
  image: {
    alignSelf: "center",
    width: "100%",
    maxWidth: 358,
    borderRadius: 16,
    backgroundColor: colors.palette.grey[800],
  },
  imageSingle: { height: 470, maxHeight: "80%" },
  imageAlbum: { height: 400, maxHeight: "70%" },
  fileLine: {
    textAlign: "center",
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[400],
  },
  footer: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 8,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  caption: {
    flex: 1,
    minHeight: SEND_SIZE,
    maxHeight: 120,
    paddingHorizontal: 16,
    paddingTop: 11,
    paddingBottom: 11,
    borderRadius: 22,
    backgroundColor: CAPTION_FIELD_BACKGROUND,
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.regular,
    color: colors.text.onBrand,
  },
  send: {
    width: SEND_SIZE,
    height: SEND_SIZE,
    borderRadius: SEND_SIZE / 2,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[600],
  },
  pressed: { opacity: 0.72 },
});
