import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  describeUpload,
  getContentTypeLabel,
  getFileDisplayName,
} from "@/features/files/file-presentation";
import { isImageContentType } from "@/features/files/file-upload-model";
import { colors, fontVariants } from "@/theme";

/**
 * Linha de um arquivo na lista (ARQ 01.32): miniatura de imagem ou documento,
 * nome, quem enviou, data e tipo. A busca só devolve arquivos liberados
 * (`searchFiles` do contrato de Arquivos), então não há selo de situação
 * (DEC-011).
 */
export default function FileCard({ file, onPress }) {
  const name = getFileDisplayName(file);
  const typeLabel = getContentTypeLabel(file.contentType);
  const upload = describeUpload(file);

  return (
    <Pressable
      accessibilityHint="Abre a pré-visualização do arquivo"
      accessibilityLabel={[name, upload, `tipo ${typeLabel}`].join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(file)}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.thumb}>
        <Icon
          color={colors.brand.primary}
          name={isImageContentType(file.contentType) ? "image" : "file-text"}
          size={20}
        />
      </View>
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>{name}</Text>
        <Text numberOfLines={2} style={styles.upload}>{upload}</Text>
        <View style={styles.badge}>
          <Text style={styles.badgeText}>{typeLabel}</Text>
        </View>
      </View>
      <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
    </Pressable>
  );
}

/** Divisor entre as linhas da lista. */
export function FileCardDivider() {
  return <View style={styles.divider} />;
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  pressed: { opacity: 0.7 },
  thumb: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, minWidth: 0, gap: 4 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  upload: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  badge: {
    alignSelf: "flex-start",
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  badgeText: {
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    lineHeight: 16,
    color: colors.brand.primary,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
});
