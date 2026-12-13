import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { describeUploadDate } from "@/features/files/file-list-model";
import { getContentTypeLabel, getFileDisplayName } from "@/features/files/file-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

function Row({ divided, hint, icon, label, meta, name, onPress, testID }) {
  return (
    <Fragment>
      {divided ? <View style={styles.divider} /> : null}
      <Pressable
        accessibilityHint={hint}
        accessibilityLabel={label}
        accessibilityRole="button"
        onPress={onPress}
        style={({ pressed }) => [styles.row, pressed && styles.pressed]}
        testID={testID}
      >
        <View style={styles.iconBox}>
          <Icon color={colors.brand.primary} name={icon} size={20} />
        </View>
        <View style={styles.texts}>
          <Text numberOfLines={2} style={styles.name}>{name}</Text>
          {meta ? <Text style={styles.meta}>{meta}</Text> : null}
        </View>
        <Icon color={colors.icon.default} name="chevron-right" size={18} />
      </Pressable>
    </Fragment>
  );
}

/**
 * Conteúdo da pasta no acesso de emergência (ARQ 02.40): as subpastas e os arquivos
 * num cartão só, sem os títulos das seções. A emergência vale também para as
 * subpastas (FR-011). O contrato não traz a quantidade de arquivos que o frame mostra
 * na subpasta: a linha fica só com o nome.
 */
export default function EmergencyContentList({ folders, files, onOpenFolder, onOpenFile }) {
  if (!folders.length && !files.length) return null;

  return (
    <View style={styles.card}>
      {folders.map((folder, index) => (
        <Row
          divided={index > 0}
          hint="Abre a pasta"
          icon="archive"
          key={folder.id}
          label={`Pasta, ${folder.name}`}
          name={folder.name}
          onPress={() => onOpenFolder(folder)}
          testID={`folder-${folder.id}`}
        />
      ))}
      {files.map((file, index) => {
        const name = getFileDisplayName(file);
        const typeLabel = getContentTypeLabel(file.contentType);
        const uploadDate = describeUploadDate(file);
        return (
          <Row
            divided={index > 0 || folders.length > 0}
            hint="Abre a pré-visualização do arquivo"
            icon="file-text"
            key={file.id}
            label={[name, uploadDate, `tipo ${typeLabel}`].join(", ")}
            meta={`${typeLabel} · ${uploadDate}`}
            name={name}
            onPress={() => onOpenFile(file)}
          />
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    paddingHorizontal: 15,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 15 },
  pressed: { opacity: 0.7 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
  texts: { flex: 1, minWidth: 0 },
  name: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  meta: {
    ...typography.p,
    ...fontVariants.inter.regular,
    marginTop: 2,
    color: colors.text.subtle,
  },
});
