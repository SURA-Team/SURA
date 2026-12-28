import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Trilha de navegação: os níveis percorridos até a tela atual.
 *
 * O último item é o lugar onde se está, então é cabeçalho, não link — mesmo que
 * receba `onPress`. Os anteriores levam de volta e só viram link quando de fato
 * têm para onde ir.
 *
 * @param {{ key?: string, label: string, onPress?: () => void }[]} items níveis
 *   da trilha, do mais externo para o atual.
 * @param {string} [accessibilityLabel] rótulo da trilha inteira.
 */
export default function Breadcrumb({ items = [], accessibilityLabel, style }) {
  const lastIndex = items.length - 1;

  return (
    <View accessibilityLabel={accessibilityLabel} style={[styles.container, style]}>
      {items.map((item, index) => {
        const isCurrent = index === lastIndex;
        const key = item.key ?? item.label;

        return (
          <Fragment key={key}>
            {index > 0 ? (
              <Icon color={colors.text.subtle} name="chevron-right" size={10} />
            ) : null}

            {isCurrent || !item.onPress ? (
              <Text
                accessibilityRole={isCurrent ? "header" : undefined}
                style={isCurrent ? styles.current : styles.item}
              >
                {item.label}
              </Text>
            ) : (
              <Pressable
                accessibilityRole="link"
                hitSlop={6}
                onPress={item.onPress}
                style={({ pressed }) => pressed && styles.pressed}
              >
                <Text style={styles.item}>{item.label}</Text>
              </Pressable>
            )}
          </Fragment>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  item: {
    ...typography.small,
    ...fontVariants.inter.medium,
    fontSize: 13,
    color: colors.text.subtle,
  },
  current: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.deep,
  },
  pressed: { opacity: 0.6 },
});
