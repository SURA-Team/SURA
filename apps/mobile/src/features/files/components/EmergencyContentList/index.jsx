import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import {
  formatFileDate,
  getContentTypeLabel,
  getFileDisplayName,
} from "@/features/files/file-presentation";
import { colors, fontVariants } from "@/theme";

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
        <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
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
        const uploadDate = `Enviado em ${formatFileDate(file.uploadedAt)}`;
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
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  // Mínimo de 70: a subpasta, só com o nome, tem a altura da linha do arquivo.
  row: { flexDirection: "row", alignItems: "center", gap: 12, minHeight: 70, paddingVertical: 12 },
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
  texts: { flex: 1, minWidth: 0, gap: 4 },
  name: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  meta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
