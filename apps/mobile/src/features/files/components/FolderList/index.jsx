import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { describeOwnerShort } from "@/features/files/folder-model";
import { colors, fontVariants } from "@/theme";

/**
 * Pastas num cartão, uma por linha (ARQ 02.01, 02.02, 02.08 e 02.49): ícone, nome,
 * a unidade dona e a seta. A subpasta compartilhada sem a pasta-mãe aparece sem o
 * caminho, só com a unidade dona (`DEC-081` q1, FR-022). O contrato não traz a
 * quantidade de arquivos e de subpastas que os frames mostram: a linha fica com a
 * unidade dona. `showOwner` falso esconde a unidade dentro de uma pasta, onde todas
 * as subpastas são da mesma. Com `contentLocked` (só o `admin`, FR-024), a seta dá
 * lugar ao cadeado, e o toque leva à negação com o acesso de emergência (02.35).
 */
export default function FolderList({ folders, onOpen, showOwner = true }) {
  return (
    <View style={styles.card}>
      {folders.map((folder, index) => {
        const owner = showOwner ? describeOwnerShort(folder.ownerUnit) : "";
        return (
          <Fragment key={folder.id}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <Pressable
              accessibilityHint="Abre a pasta"
              accessibilityLabel={["Pasta", folder.name, owner, folder.contentLocked ? "sem acesso" : ""]
                .filter(Boolean)
                .join(", ")}
              accessibilityRole="button"
              onPress={() => onOpen?.(folder)}
              style={({ pressed }) => [styles.row, pressed && styles.pressed]}
              testID={`folder-${folder.id}`}
            >
              <View style={styles.iconBox}>
                <Icon color={colors.wireframe.stateWarningIcon} name="folder" size={20} />
              </View>
              <View style={styles.texts}>
                <Text numberOfLines={2} style={styles.name}>{folder.name}</Text>
                {owner ? <Text style={styles.meta}>{owner}</Text> : null}
              </View>
              {folder.contentLocked ? (
                <Icon color={colors.icon.muted} name="lock" size={18} />
              ) : (
                <Icon color={colors.palette.grey[400]} name="chevron-right" size={16} />
              )}
            </Pressable>
          </Fragment>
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
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  pressed: { opacity: 0.7 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  iconBox: {
    width: 44,
    height: 44,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.wireframe.stateWarningSurface,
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
