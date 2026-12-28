import { Image } from "expo-image";
import { Linking, Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Imagem em tela cheia (SPEC-029, T029; CHAT 29.08): fundo escuro, o "x", o
 * nome de quem enviou e quando, o baixar e a legenda. A imagem vem da URL de
 * 15 minutos, só na memória (DEC-017 q4); baixar abre a mesma URL no aparelho.
 *
 * @param {{ visible: boolean, url?: string | null, authorName?: string, when?: string,
 *   caption?: string | null, onClose: () => void }} props
 */
export default function ImageViewer({ visible, url, authorName, when, caption, onClose }) {
  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent visible={visible}>
      <SafeAreaView edges={["top", "bottom"]} style={styles.screen}>
        <View style={styles.header}>
          <Pressable
            accessibilityLabel="Fechar"
            accessibilityRole="button"
            hitSlop={10}
            onPress={onClose}
            style={styles.iconButton}
          >
            <Icon color={colors.text.onBrand} name="x" size={24} />
          </Pressable>
          <View style={styles.titles}>
            {authorName ? (
              <Text numberOfLines={1} style={styles.title}>
                {authorName}
              </Text>
            ) : null}
            {when ? <Text style={styles.subtitle}>{when}</Text> : null}
          </View>
          {url ? (
            <Pressable
              accessibilityLabel="Baixar imagem"
              accessibilityRole="button"
              hitSlop={10}
              onPress={() => Linking.openURL(url).catch(() => {})}
              style={styles.iconButton}
              testID="image-viewer-download"
            >
              <Icon color={colors.text.onBrand} name="download-phosphor" size={20} />
            </Pressable>
          ) : null}
        </View>
        <View style={styles.body}>
          {url ? (
            <Image
              accessibilityLabel="Imagem"
              contentFit="contain"
              source={{ uri: url }}
              style={styles.image}
              testID="image-viewer-image"
            />
          ) : null}
        </View>
        {caption ? <Text style={styles.caption}>{caption}</Text> : null}
      </SafeAreaView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.palette.grey[900] },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  iconButton: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  titles: { flex: 1, gap: 2 },
  title: {
    fontSize: 16,
    lineHeight: 22,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  subtitle: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[400],
  },
  body: { flex: 1, justifyContent: "center" },
  image: { width: "100%", height: 520, maxHeight: "100%" },
  caption: {
    paddingHorizontal: 16,
    paddingVertical: 16,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.regular,
    color: colors.text.onBrand,
  },
});
