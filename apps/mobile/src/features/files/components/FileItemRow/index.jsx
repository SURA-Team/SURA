import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import ProgressBar from "@/components/ui/ProgressBar";
import { isImageContentType } from "@/features/files/file-upload-model";
import { colors, fontVariants } from "@/theme";

export const FILE_ITEM_BADGES = Object.freeze({
  sent: {
    label: "Enviado",
    background: colors.wireframe.successBadgeSurface,
    color: colors.wireframe.successBadgeText,
  },
  released: {
    label: "Liberado",
    background: colors.wireframe.successBadgeSurface,
    color: colors.wireframe.successBadgeText,
  },
  quarantined: {
    label: "Em verificação",
    background: colors.wireframe.warningNoticeSurface,
    color: colors.wireframe.warningNoticeText,
  },
  removed: {
    label: "Recusado",
    background: colors.wireframe.dangerNoticeSurface,
    color: colors.wireframe.dangerNoticeText,
  },
  failed: {
    label: "Falhou",
    background: colors.wireframe.dangerNoticeSurface,
    color: colors.wireframe.dangerNoticeText,
  },
  unavailable: {
    label: "Indisponível",
    background: colors.status.neutralBackground,
    color: colors.status.neutralText,
  },
});

/**
 * Linha de um arquivo do envio (ARQ 01.02, 01.06, 01.12, 01.14, 01.16 e 01.22):
 * miniatura de imagem ou documento, nome, linha de detalhe e, se houver, selo,
 * barra de andamento, ação de texto e botão de remover.
 *
 * @param {object} badge um de `FILE_ITEM_BADGES`.
 * @param {"default" | "danger"} [detailTone] o detalhe em vermelho, para a
 *   recusa e a falha do item.
 * @param {{ sentBytes: number, totalBytes: number } | null} [progress]
 * @param {{ label: string, onPress: () => void }} [link] ação de texto abaixo
 *   do detalhe, como "Enviar nova versão".
 * @param {() => void} [onRemove] mostra o "x" de tirar o arquivo do envio.
 */
export default function FileItemRow({
  name,
  contentType,
  detail,
  detailTone = "default",
  badge,
  progress,
  link,
  onRemove,
}) {
  return (
    <View style={styles.row}>
      <View style={styles.thumb}>
        <Icon
          color={colors.brand.primary}
          name={isImageContentType(contentType) ? "image" : "file-text"}
          size={20}
        />
      </View>

      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        {detail ? (
          <Text style={[styles.detail, detailTone === "danger" && styles.detailDanger]}>
            {detail}
          </Text>
        ) : null}
        {progress ? (
          <ProgressBar
            color={colors.brand.primary}
            max={progress.totalBytes}
            style={styles.progress}
            value={progress.sentBytes}
          />
        ) : null}
        {link ? (
          <Pressable
            accessibilityRole="button"
            hitSlop={{ top: 12, bottom: 12 }}
            onPress={link.onPress}
            style={({ pressed }) => pressed && styles.pressed}
          >
            <Text style={styles.link}>{link.label}</Text>
          </Pressable>
        ) : null}
      </View>

      {badge ? (
        <View
          accessibilityLabel={`Situação: ${badge.label}`}
          style={[styles.badge, { backgroundColor: badge.background }]}
        >
          <Text style={[styles.badgeText, { color: badge.color }]}>{badge.label}</Text>
        </View>
      ) : null}

      {onRemove ? (
        <Pressable
          accessibilityLabel={`Remover ${name}`}
          accessibilityRole="button"
          hitSlop={8}
          onPress={onRemove}
          style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.grey[600]} name="remove-file" size={20} />
        </Pressable>
      ) : null}
    </View>
  );
}

/** Divisor entre as linhas de uma lista de arquivos. */
export function FileItemDivider() {
  return <View style={styles.divider} />;
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 12,
  },
  thumb: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 4 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  detail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  detailDanger: { color: colors.wireframe.dangerNoticeText },
  progress: { height: 5, backgroundColor: colors.palette.grey[200] },
  link: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
  },
  badgeText: { ...fontVariants.inter.semiBold, fontSize: 11, lineHeight: 16 },
  remove: {
    width: 44,
    height: 44,
    marginRight: -12,
    alignItems: "center",
    justifyContent: "center",
  },
  pressed: { opacity: 0.7 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
});
