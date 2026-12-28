import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

// Linha de 19, com 44 de toque. A folga fica quase toda embaixo: quando o caminho
// ocupa duas linhas, a de cima de um link cobriria o texto da linha anterior.
const LINK_HIT_SLOP = { top: 4, bottom: 21, left: 2, right: 2 };

/**
 * Trilha de navegação: os níveis percorridos até a tela atual, todos em cinza e
 * separados por "›" (ARQ 02.02 e 02.03).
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
              <Text
                accessibilityElementsHidden
                importantForAccessibility="no-hide-descendants"
                style={styles.item}
              >
                ›
              </Text>
            ) : null}

            {isCurrent || !item.onPress ? (
              <Text accessibilityRole={isCurrent ? "header" : undefined} style={styles.item}>
                {item.label}
              </Text>
            ) : (
              <Pressable
                accessibilityRole="link"
                hitSlop={LINK_HIT_SLOP}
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
    // O caminho longo continua na linha de baixo, como o texto do frame.
    flexWrap: "wrap",
    alignItems: "center",
    columnGap: 4,
  },
  item: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.6 },
});
