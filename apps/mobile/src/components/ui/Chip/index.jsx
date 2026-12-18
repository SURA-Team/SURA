import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * Pílula de texto. Duas formas nos wireframes:
 *
 * - etiqueta, como os setores vinculados do PROP 03 (sem `onRemove`);
 * - filtro aplicado, com o "x" para retirá-lo, como no PROP 01.8 (`onRemove`).
 *
 * Com `onPress`, a etiqueta é tocável (o "+5 setores" do PROP 03).
 *
 * @param {object} [textStyle] estilo do rótulo, por cima do padrão, para a tela
 *   que segue outro frame (como os perfis do cargo, CARG 07.16 e 07.27, e os
 *   setores do PROP 05.12 e do PROP 09.01).
 * @param {string} [removeIconName] ícone do "x" do filtro aplicado.
 * @param {string} [removeIconColor] cor do "x" do filtro aplicado.
 * @param {number} [removeIconSize] tamanho do "x" do filtro aplicado.
 */
export default function Chip({
  label,
  onPress,
  onRemove,
  removeLabel,
  removeIconName = "close",
  removeIconColor = colors.brand.deep,
  removeIconSize = 12,
  style,
  textStyle,
}) {
  if (onRemove) {
    return (
      <View style={[styles.filter, style]}>
        <Text style={[styles.filterText, textStyle]}>{label}</Text>
        <Pressable
          accessibilityLabel={removeLabel ?? `Remover ${label}`}
          accessibilityRole="button"
          hitSlop={10}
          onPress={onRemove}
        >
          <Icon color={removeIconColor} name={removeIconName} size={removeIconSize} />
        </Pressable>
      </View>
    );
  }

  const content = <Text style={[styles.tagText, textStyle]}>{label}</Text>;

  if (!onPress) return <View style={[styles.tag, style]}>{content}</View>;

  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.tag, pressed && styles.pressed, style]}
    >
      {content}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  tag: {
    paddingVertical: 6,
    paddingHorizontal: 14,
    borderRadius: 16,
    backgroundColor: colors.palette.primary[50],
  },
  tagText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.deep,
  },
  filter: {
    paddingTop: 6,
    paddingBottom: 6,
    paddingLeft: 12,
    paddingRight: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.primary[100],
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  filterText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 16,
    color: colors.brand.deep,
  },
  pressed: { opacity: 0.72 },
});
