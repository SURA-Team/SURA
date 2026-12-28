import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Pessoa numa lista: avatar, nome e uma linha de apoio (o cargo, por exemplo).
 *
 * - Sem `bordered`, é a linha da equipe do setor (PROP 09.03 e 09.05): avatar
 *   colorido de 40, nome em 16 e o cargo em 13.
 * - Com `bordered`, é o cartão do responsável na edição (PROP 05.1), que
 *   costuma levar a ação "Remover".
 *
 * @param {import("react").ReactNode} [badge] selo depois do nome. Os
 *   responsáveis da propriedade, com o "Principal", usam
 *   `PropertyManagersList` (SPEC-013).
 * @param {{ label: string, onPress: () => void }} [secondaryAction] ação de
 *   texto neutra, antes da de risco, como "Tornar principal".
 * @param {{ label: string, onPress: () => void }} [action] ação de risco à
 *   direita, em vermelho.
 */
export default function PersonRow({
  name,
  subtitle,
  uri,
  bordered = false,
  badge,
  secondaryAction,
  action,
  style,
}) {
  return (
    <View style={[styles.row, bordered && styles.bordered, style]}>
      <Avatar colored={!bordered} name={name} size={bordered ? 38 : 40} uri={uri} />
      <View style={styles.texts}>
        <Text numberOfLines={1} style={styles.name}>
          {name}
        </Text>
        {subtitle ? (
          <Text numberOfLines={2} style={styles.subtitle}>
            {subtitle}
          </Text>
        ) : null}
      </View>
      {badge ? <View style={styles.badge}>{badge}</View> : null}
      {secondaryAction ? (
        <Pressable
          accessibilityLabel={`${secondaryAction.label} ${name}`}
          accessibilityRole="button"
          hitSlop={10}
          onPress={secondaryAction.onPress}
        >
          <Text style={styles.secondaryAction}>{secondaryAction.label}</Text>
        </Pressable>
      ) : null}
      {action ? (
        <Pressable
          accessibilityLabel={`${action.label} ${name}`}
          accessibilityRole="button"
          hitSlop={10}
          onPress={action.onPress}
        >
          <Text style={styles.action}>{action.label}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { minHeight: 64, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  bordered: {
    minHeight: 66,
    padding: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[300],
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  badge: { alignSelf: "center" },
  name: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  subtitle: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  secondaryAction: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  action: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.palette.red[900],
  },
});
