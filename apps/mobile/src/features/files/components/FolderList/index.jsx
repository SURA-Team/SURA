import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { describeOwnerShort } from "@/features/files/folder-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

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
                <Icon color={colors.palette.yellow[700]} name="folder" size={20} />
              </View>
              <View style={styles.texts}>
                <Text numberOfLines={2} style={styles.name}>{folder.name}</Text>
                {owner ? <Text style={styles.meta}>{owner}</Text> : null}
              </View>
              <Icon
                color={folder.contentLocked ? colors.icon.muted : colors.icon.default}
                name={folder.contentLocked ? "lock" : "chevron-right"}
                size={18}
              />
            </Pressable>
          </Fragment>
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
    backgroundColor: colors.palette.yellow[50],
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
