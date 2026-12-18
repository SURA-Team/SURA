import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Caixas de efeitos dos pop-ups de inativação e de retirada dos frames 10.x da
 * SPEC-010 (PROP, SET, CARG e VINC): fundo branco, borda cinza, uma linha por
 * efeito com o ícone de 16, e, quando a caixa tem `title`, o rótulo em caixa
 * alta ("O QUE IMPEDE", "AO INATIVAR, TAMBÉM").
 *
 * @param {Array<{ title?: string, rows: Array<{ icon: string, iconColor?: string, text: string }> }>} sections
 */
export default function ImpactSections({ sections }) {
  const visible = (sections ?? []).filter((section) => section.rows.length > 0);

  if (visible.length === 0) return null;

  return (
    <View style={styles.list}>
      {visible.map((section, index) => (
        <View key={section.title ?? `section-${index}`} style={styles.box}>
          {section.title ? <Text style={styles.title}>{section.title}</Text> : null}
          {section.rows.map((row) => (
            <View key={row.text} style={styles.row}>
              <Icon
                color={row.iconColor ?? colors.palette.grey[600]}
                name={row.icon}
                size={16}
              />
              <Text style={styles.text}>{row.text}</Text>
            </View>
          ))}
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { alignSelf: "stretch", gap: 16 },
  box: {
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  title: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
    textTransform: "uppercase",
  },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 8 },
  text: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[600],
  },
});
