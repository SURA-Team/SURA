import { StyleSheet, Text, TextInput, View } from "react-native";
import Button, {
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "../Button";
import Icon from "../Icon";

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
        <Icon color="#73788B" name="search" size={20} />
        <TextInput
          accessibilityLabel={placeholder}
          autoCapitalize="none"
          autoCorrect={false}
          onChangeText={onChangeText}
          onSubmitEditing={() => onSubmit?.(value)}
          placeholder={placeholder}
          placeholderTextColor="#777B8C"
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
        iconColor={filtersVisible ? "#FFFFFF" : "#5147D8"}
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
    gap: 12,
  },
  inputContainer: {
    minWidth: 0,
    flex: 1,
    height: 48,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderWidth: 1,
    borderColor: "#DFE1E8",
    borderRadius: 13,
    backgroundColor: "#FFFFFF",
  },
  input: {
    minWidth: 0,
    flex: 1,
    height: "100%",
    paddingVertical: 0,
    color: "#202534",
    fontFamily: "Inter_400Regular",
    fontSize: 14,
  },
  filterButton: {
    width: 92,
    paddingHorizontal: 10,
    borderRadius: 13,
  },
  filterButtonText: {
    fontFamily: "Inter_600SemiBold",
    fontSize: 13,
  },
});
