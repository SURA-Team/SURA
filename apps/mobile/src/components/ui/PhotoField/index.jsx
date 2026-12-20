import { Image } from "expo-image";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants, typography } from "@/theme";

export const PHOTO_FIELD_MODES = Object.freeze({
  // Cadastro: área tracejada, pré-visualização com nome e tamanho (PROP 02.4 e
  // 02.5 · Foto — Pré-visualização).
  CREATE: "create",
  // Edição: foto atual com selo e ações lado a lado (PROP 04.4 e 04.9).
  EDIT: "edit",
});

/** "1,8 MB" ou "820 KB". */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return "";
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;

  return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

function OutlineAction({ icon, label, onPress, danger, compact, style }) {
  return (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      iconColor={danger ? colors.palette.red[700] : colors.brand.primary}
      iconLeft={icon}
      iconSize={14}
      label={label}
      onPress={onPress}
      size={BUTTON_SIZES.LARGE}
      style={[
        styles.outlineAction,
        danger && styles.dangerAction,
        style,
      ]}
      textStyle={[
        compact ? styles.compactActionText : styles.actionText,
        danger && styles.dangerActionText,
      ]}
    />
  );
}

/**
 * Foto com os estados dos wireframes de propriedade. Só cuida da aparência:
 * escolher, enviar e remover ficam com quem usa.
 *
 * @param {{ source: object, cachePolicy?: string, name?: string,
 *   sizeBytes?: number, isCurrent?: boolean }} [photo] foto à vista; `source` é
 *   a fonte do `Image` e `cachePolicy`, a do `expo-image`.
 * @param {boolean} [isUploading] a foto escolhida está sendo enviada.
 * @param {{ title: string, message: string }} [error] falha ao escolher ou
 *   enviar (PROP 02.6 · Foto — Erro de envio).
 * @param {() => void} onPick abre a escolha da imagem.
 * @param {() => void} [onRemove] retira a foto.
 */
export default function PhotoField({
  mode = PHOTO_FIELD_MODES.CREATE,
  photo,
  isUploading = false,
  error,
  onPick,
  onRemove,
  description,
}) {
  const isEdit = mode === PHOTO_FIELD_MODES.EDIT;

  if (error) {
    return (
      <View style={styles.container}>
        <Pressable
          accessibilityLabel={`${error.title}. ${error.message}. Escolher outra foto`}
          accessibilityRole="button"
          onPress={onPick}
          style={[styles.dropZone, styles.dropZoneError]}
        >
          <Icon color={colors.wireframe.errorStrong} name="alert-circle" size={32} />
          <Text style={styles.dropTitle}>{error.title}</Text>
          <Text style={styles.dropHint}>{error.message}</Text>
        </Pressable>
        <OutlineAction label="Escolher outra foto" onPress={onPick} />
      </View>
    );
  }

  if (!photo) {
    if (isEdit) {
      return (
        <View style={styles.container}>
          <View style={styles.emptyEdit}>
            <Icon color={colors.brand.primary} name="image" size={36} />
            <Text style={styles.emptyTitle}>Nenhuma foto adicionada</Text>
            <Text style={styles.emptyHint}>JPEG, PNG, WebP ou HEIC, até 10 MB</Text>
          </View>
          <OutlineAction compact icon="upload" label="Adicionar foto" onPress={onPick} />
        </View>
      );
    }

    // Bloco Foto da revisão do cadastro (PROP 05.52): o texto fica no bloco,
    // e aqui só a ação.
    return (
      <View style={styles.container}>
        <OutlineAction label="Adicionar foto" onPress={onPick} />
      </View>
    );
  }

  const preview = (
    <View style={[styles.preview, isEdit ? styles.previewEdit : styles.previewCreate]}>
      {photo.source ? (
        <Image
          accessibilityLabel={description || "Foto da propriedade"}
          accessible
          cachePolicy={photo.cachePolicy}
          contentFit="cover"
          source={photo.source}
          style={StyleSheet.absoluteFill}
        />
      ) : (
        <Icon color={colors.brand.primary} name="image" size={40} />
      )}
      {isEdit ? (
        <View style={styles.badge}>
          <Text style={styles.badgeText}>{photo.isCurrent ? "Foto atual" : "Nova foto"}</Text>
        </View>
      ) : null}
      {isUploading ? (
        <View style={styles.uploading}>
          <Loading accessibilityLabel="Enviando foto" color={colors.text.onBrand} />
        </View>
      ) : null}
    </View>
  );

  const fileInfo = [photo.name, formatFileSize(photo.sizeBytes)].filter(Boolean).join(" · ");

  // Edição: "Substituir foto" com a foto atual (PROP 05.33) e "Trocar foto"
  // com a nova, que mostra o arquivo escolhido (PROP 05.44).
  if (isEdit) {
    return (
      <View style={styles.container}>
        {preview}
        {!photo.isCurrent && fileInfo && !isUploading ? (
          <View style={styles.fileRow}>
            <Icon color={colors.palette.green[700]} name="check" size={18} />
            <Text numberOfLines={1} style={styles.fileText}>
              {fileInfo}
            </Text>
          </View>
        ) : null}
        <View style={styles.actionsRow}>
          <OutlineAction
            compact
            icon="upload"
            label={photo.isCurrent ? "Substituir foto" : "Trocar foto"}
            onPress={onPick}
            style={styles.flex}
          />
          <OutlineAction compact danger icon="trash" label="Remover foto" onPress={onRemove} style={styles.flex} />
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {preview}
      {fileInfo && !isUploading ? (
        <View style={styles.fileRow}>
          <Icon color={colors.palette.green[700]} name="check" size={18} />
          <Text numberOfLines={1} style={styles.fileText}>
            {fileInfo}
          </Text>
        </View>
      ) : null}
      <OutlineAction label="Trocar foto" onPress={onPick} />
      <Pressable
        accessibilityRole="button"
        onPress={onRemove}
        style={({ pressed }) => [styles.removeText, pressed && styles.pressed]}
      >
        <Icon color={colors.wireframe.errorText} name="trash" size={18} />
        <Text style={styles.removeLabel}>Remover foto</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  flex: { flex: 1 },
  dropZone: {
    padding: 16,
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: colors.palette.grey[200],
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  dropZoneError: {
    borderColor: colors.wireframe.errorStrong,
    backgroundColor: colors.wireframe.errorSurface,
  },
  dropTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
    textAlign: "center",
  },
  dropHint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
    textAlign: "center",
  },
  emptyEdit: {
    minHeight: 160,
    padding: 16,
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderWidth: 1.5,
    borderStyle: "dashed",
    borderColor: colors.wireframe.emptyPhotoBorder,
    borderRadius: 12,
    backgroundColor: colors.wireframe.emptyPhotoSurface,
  },
  emptyTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 18,
    color: colors.palette.grey[900],
  },
  emptyHint: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[500],
  },
  preview: {
    width: "100%",
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
    borderRadius: 12,
    backgroundColor: colors.wireframe.photoPlaceholder,
  },
  previewCreate: { height: 180 },
  previewEdit: { height: 160 },
  badge: {
    position: "absolute",
    top: 12,
    left: 12,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 100,
    backgroundColor: colors.wireframe.photoBadge,
  },
  badgeText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  uploading: {
    ...StyleSheet.absoluteFillObject,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.modal,
  },
  fileRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  fileText: {
    ...fontVariants.inter.medium,
    flex: 1,
    fontSize: 13,
    lineHeight: 16,
    color: colors.palette.grey[800],
  },
  actionsRow: { flexDirection: "row", gap: 10 },
  outlineAction: {
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  dangerAction: { borderColor: colors.palette.red[700] },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  compactActionText: { ...fontVariants.inter.semiBold, fontSize: 12, lineHeight: 16 },
  dangerActionText: { color: colors.palette.red[900] },
  removeText: {
    height: 40,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  removeLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 18,
    color: colors.wireframe.errorText,
  },
  pressed: { opacity: 0.8 },
});
