import { Image } from "expo-image";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { albumCountText } from "@/features/chat/attachment-model";
import { CHAT_ALBUM_MAX_IMAGES } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

const THUMB_SIZE = 64;

/**
 * Miniaturas do álbum antes do envio (SPEC-029, T029; CHAT 29.03): a
 * selecionada com a borda branca, o "+" para escolher mais enquanto cabem e
 * "{n} de 10 imagens selecionadas". O frame não desenha tirar uma imagem do
 * álbum (pedido à UX/UI).
 *
 * @param {{ images: { uri: string }[], selectedIndex: number, onSelect: (index: number) => void,
 *   onAddMore?: () => void }} props
 */
export default function AlbumPreview({ images, selectedIndex, onSelect, onAddMore }) {
  const canAddMore = typeof onAddMore === "function" && images.length < CHAT_ALBUM_MAX_IMAGES;

  return (
    <View style={styles.container}>
      <ScrollView contentContainerStyle={styles.strip} horizontal showsHorizontalScrollIndicator={false}>
        {images.map((image, index) => (
          <Pressable
            accessibilityLabel={`Imagem ${index + 1} de ${images.length}`}
            accessibilityRole="button"
            accessibilityState={{ selected: index === selectedIndex }}
            key={`${image.uri}-${index}`}
            onPress={() => onSelect(index)}
            style={[styles.thumb, index === selectedIndex && styles.thumbSelected]}
            testID={`album-thumb-${index}`}
          >
            <Image contentFit="cover" source={{ uri: image.uri }} style={styles.thumbImage} />
          </Pressable>
        ))}
        {canAddMore ? (
          <Pressable
            accessibilityLabel="Escolher mais imagens"
            accessibilityRole="button"
            onPress={onAddMore}
            style={[styles.thumb, styles.addTile]}
            testID="album-add-more"
          >
            <Icon color={colors.text.onBrand} name="plus-phosphor" size={20} />
          </Pressable>
        ) : null}
      </ScrollView>
      <Text style={styles.count}>{albumCountText(images.length)}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 8 },
  strip: { gap: 8 },
  thumb: {
    width: THUMB_SIZE,
    height: THUMB_SIZE,
    borderRadius: 10,
    overflow: "hidden",
    borderWidth: 2,
    borderColor: "transparent",
  },
  thumbSelected: { borderColor: colors.text.onBrand },
  thumbImage: { width: "100%", height: "100%" },
  addTile: {
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.palette.grey[600],
  },
  count: {
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[400],
    textAlign: "center",
  },
});
