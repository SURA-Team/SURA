import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { describeUploadDate } from "@/features/files/file-list-model";
import {
  CONTENT_TYPE_BADGE,
  QUARANTINED_BADGE,
  getContentTypeLabel,
  getFileDisplayName,
} from "@/features/files/file-presentation";
import { FILE_STATUS } from "@/services/files/files-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Cartão de um arquivo na busca (ARQ 01). O arquivo liberado não tem selo de
 * situação; o em verificação ganha o selo ao lado do tipo (ARQ 01.10).
 *
 * @param {string | null} [uploaderName] responsável pelo envio; sem ele, a
 *   linha não aparece.
 */
export default function FileCard({ file, uploaderName, onPress }) {
  const name = getFileDisplayName(file);
  const typeLabel = getContentTypeLabel(file.contentType);
  const uploadDate = describeUploadDate(file);
  const isQuarantined = file.status === FILE_STATUS.QUARANTINED;

  return (
    <Pressable
      accessibilityHint="Abre a pré-visualização do arquivo"
      accessibilityLabel={[
        name,
        uploadDate,
        uploaderName ? `enviado por ${uploaderName}` : null,
        `tipo ${typeLabel}`,
        isQuarantined ? QUARANTINED_BADGE.label : null,
      ]
        .filter(Boolean)
        .join(", ")}
      accessibilityRole="button"
      onPress={() => onPress?.(file)}
      style={({ pressed }) => [styles.card, pressed && styles.cardPressed]}
    >
      <View style={styles.headerRow}>
        <View style={styles.iconBox}>
          <Icon color={colors.brand.primary} name="file" size={20} />
        </View>
        <View style={styles.identity}>
          <Text numberOfLines={2} style={styles.name}>{name}</Text>
          <Text style={styles.date}>{uploadDate}</Text>
          {uploaderName ? (
            <Text numberOfLines={1} style={styles.date}>
              Enviado por {uploaderName}
            </Text>
          ) : null}
        </View>
        <Icon color={colors.icon.default} name="chevron-right" size={18} />
      </View>

      <View style={styles.badges}>
        <StatusBadge
          accessibilityLabel={`Tipo: ${typeLabel}`}
          background={CONTENT_TYPE_BADGE.background}
          color={CONTENT_TYPE_BADGE.color}
          label={typeLabel}
        />
        {isQuarantined ? (
          <StatusBadge
            background={QUARANTINED_BADGE.background}
            color={QUARANTINED_BADGE.color}
            label={QUARANTINED_BADGE.label}
          />
        ) : null}
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 15,
    gap: 12,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  cardPressed: { opacity: 0.84, transform: [{ scale: 0.99 }] },
  headerRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
  identity: { flex: 1, minWidth: 0 },
  name: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  date: {
    ...typography.p,
    ...fontVariants.inter.regular,
    marginTop: 2,
    color: colors.text.subtle,
  },
  badges: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
});
