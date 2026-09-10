import { StyleSheet, Text, TextInput, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

export default function PropertySearchSection({
  value = "",
  onChangeText,
  onSubmit,
  placeholder = "Buscar propriedade",
  filterLabel = "Filtros",
  filterAccessibilityLabel = "Exibir filtros",
  filtersVisible = false,
  onFilterPress,
  style,
}) {
  return (
    <View style={[styles.container, style]}>
      <View style={styles.inputContainer}>
        <Icon color={colors.icon.subtle} name="search" size={20} />
        <TextInput
          accessibilityLabel={placeholder}
          autoCapitalize="none"
          autoCorrect={false}
          onChangeText={onChangeText}
          onSubmitEditing={() => onSubmit?.(value)}
          placeholder={placeholder}
          placeholderTextColor={colors.text.placeholder}
          returnKeyType="search"
          style={styles.input}
          value={value}
        />
      </View>

      <Button
        accessibilityLabel={filterAccessibilityLabel}
        accessibilityState={{ expanded: filtersVisible }}
        buttonStyle={
          filtersVisible ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE
        }
        iconColor={filtersVisible ? colors.text.onBrand : colors.brand.primaryVivid}
        iconLeft="filter"
        iconSize={17}
        label={filterLabel}
        onPress={onFilterPress}
        size={BUTTON_SIZES.LARGE}
        style={styles.filterButton}
        textStyle={styles.filterButtonText}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.md,
  },
  inputContainer: {
    minWidth: 0,
    flex: 1,
    height: 48,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: spacing.smd,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: radii.r13,
    backgroundColor: colors.surface.default,
  },
  input: {
    ...typography.p,
    ...fontVariants.inter.regular,
    minWidth: 0,
    flex: 1,
    height: "100%",
    paddingVertical: 0,
    color: colors.text.primary,
  },
  filterButton: {
    width: 92,
    paddingHorizontal: spacing.smd,
    borderRadius: radii.r13,
  },
  filterButtonText: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
  },
});
