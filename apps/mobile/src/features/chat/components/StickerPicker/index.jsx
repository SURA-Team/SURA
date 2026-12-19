import { useContext, useState } from "react";
import { Image, Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import { EmojiGrid } from "@/features/chat/components/EmojiPicker";
import { STICKERS } from "@/features/chat/sticker-model";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });
const COLUMNS = 4;
// A arte ocupa 72 pontos no quadro de 80 × 88 (CHAT 30.03).
const TILE_STICKER_SIZE = 72;

export const STICKER_PICKER_TAB = Object.freeze({
  EMOJIS: "emojis",
  STICKERS: "stickers",
});
export const STICKER_PACK_TITLE = "Pacote fixo do S.U.R.A.";

/**
 * Seletor do campo de escrever (SPEC-030, T063; CHAT 30.02 e 30.03): as abas
 * "Emojis" e "Figurinhas" numa folha na base da tela. O emoji entra no texto
 * (`onEmoji`); a figurinha do pacote fixo é enviada na hora (`onSticker`) e
 * fecha a folha. Só o pacote fixo do S.U.R.A.: não há figurinha própria
 * (DEC-008 q3, cenários 4.1 e 4.3).
 *
 * @param {object} props
 * @param {boolean} props.visible
 * @param {(emoji: string) => void} props.onEmoji
 * @param {(stickerId: string) => void} props.onSticker
 * @param {() => void} props.onClose
 */
export default function StickerPicker({
  visible,
  onEmoji,
  onSticker,
  onClose,
}) {
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const [tab, setTab] = useState(STICKER_PICKER_TAB.EMOJIS);
  const rows = [];
  for (let index = 0; index < STICKERS.length; index += COLUMNS) {
    rows.push(STICKERS.slice(index, index + COLUMNS));
  }

  function chooseSticker(stickerId) {
    onClose?.();
    onSticker(stickerId);
  }

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={Boolean(visible)}
    >
      <View style={styles.overlay}>
        <Pressable
          accessibilityLabel="Fechar emojis e figurinhas"
          onPress={onClose}
          style={StyleSheet.absoluteFill}
        />
        <View
          accessibilityViewIsModal
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}
          testID="sticker-picker"
        >
          <View style={styles.handle} />
          <View accessibilityRole="tablist" style={styles.tabs}>
            <Tab
              active={tab === STICKER_PICKER_TAB.EMOJIS}
              label="Emojis"
              onPress={() => setTab(STICKER_PICKER_TAB.EMOJIS)}
            />
            <Tab
              active={tab === STICKER_PICKER_TAB.STICKERS}
              label="Figurinhas"
              onPress={() => setTab(STICKER_PICKER_TAB.STICKERS)}
            />
          </View>
          {tab === STICKER_PICKER_TAB.EMOJIS ? (
            <View style={styles.emojis}>
              <EmojiGrid
                labelOf={(emoji) => `Inserir ${emoji}`}
                onChoose={onEmoji}
              />
            </View>
          ) : (
            <>
              <Text style={styles.title}>{STICKER_PACK_TITLE}</Text>
              <View style={styles.grid} testID="sticker-grid">
                {rows.map((row) => (
                  <View key={row[0].id} style={styles.row}>
                    {row.map((sticker) => (
                      <Pressable
                        accessibilityLabel={`Enviar figurinha ${sticker.name}`}
                        accessibilityRole="button"
                        key={sticker.id}
                        onPress={() => chooseSticker(sticker.id)}
                        style={({ pressed }) => [
                          styles.tile,
                          pressed && styles.pressed,
                        ]}
                        testID={`sticker-${sticker.id}`}
                      >
                        <StickerImage
                          size={TILE_STICKER_SIZE}
                          source={sticker.source}
                        />
                      </Pressable>
                    ))}
                  </View>
                ))}
              </View>
            </>
          )}
        </View>
      </View>
    </Modal>
  );
}

/**
 * O PNG da figurinha em `size` pontos. Como a instância do componente nos
 * frames, a medida inclui a sombra em volta da arte.
 */
export function StickerImage({ source, size, accessibilityLabel }) {
  return (
    <Image
      accessibilityLabel={accessibilityLabel}
      accessibilityRole={accessibilityLabel ? "image" : undefined}
      resizeMode="contain"
      source={source}
      style={{ width: size, height: size }}
    />
  );
}

function Tab({ active, label, onPress }) {
  return (
    <Pressable
      accessibilityRole="tab"
      accessibilityState={{ selected: active }}
      onPress={onPress}
      style={[styles.tab, active && styles.tabActive]}
    >
      <Text style={[styles.tabText, active && styles.tabTextActive]}>
        {label}
      </Text>
    </Pressable>
  );
}

// Valores do CHAT 30.02 e do CHAT 30.03.
const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    gap: 6,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  tabs: {
    flexDirection: "row",
    gap: 4,
    padding: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tab: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 8,
    paddingVertical: 12,
    borderRadius: 10,
  },
  tabActive: { backgroundColor: colors.surface.default },
  tabText: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  tabTextActive: {
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  emojis: { paddingTop: 10 },
  title: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  grid: { gap: 8 },
  row: { flexDirection: "row", justifyContent: "space-between" },
  tile: {
    width: 80,
    height: 88,
    paddingTop: 8,
    paddingLeft: 4,
    borderRadius: 16,
    overflow: "hidden",
    backgroundColor: colors.palette.primary[50],
  },
  pressed: { opacity: 0.72 },
});
