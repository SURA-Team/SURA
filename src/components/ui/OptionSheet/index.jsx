import {
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Folha ancorada na base da tela com uma lista de opções de escolha única. É a
 * lista do `SelectField` e serve a qualquer escolha disparada por um botão, como
 * "Adicionar novo responsável" (PROP 05.1).
 *
 * @param {{ label: string, value: unknown, description?: string }[]} options
 * @param {(option) => void} onSelect chamado com a opção; a folha não fecha
 *   sozinha, `onClose` fica com quem usa.
 */
export default function OptionSheet({
  visible,
  title,
  options = [],
  value,
  onSelect,
  onClose,
  emptyLabel = "Nenhuma opção disponível",
}) {
  const insets = useSafeAreaInsets();

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable accessibilityLabel="Fechar lista" onPress={onClose} style={styles.overlay}>
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable
          accessibilityRole="menu"
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
        >
          <View style={styles.handle} />
          <Text style={styles.title}>{title}</Text>

          <ScrollView
            bounces={false}
            contentContainerStyle={styles.list}
            showsVerticalScrollIndicator={false}
          >
            {options.length === 0 ? (
              <Text style={styles.empty}>{emptyLabel}</Text>
            ) : null}
            {options.map((option) => {
              const isSelected = option.value === value;

              return (
                <Pressable
                  accessibilityRole="menuitem"
                  accessibilityState={{ selected: isSelected }}
                  key={String(option.value)}
                  onPress={() => onSelect(option)}
                  style={({ pressed }) => [
                    styles.option,
                    isSelected && styles.optionSelected,
                    pressed && styles.pressed,
                  ]}
                >
                  <View style={styles.optionTexts}>
                    <Text style={[styles.optionText, isSelected && styles.optionTextSelected]}>
                      {option.label}
                    </Text>
                    {option.description ? (
                      <Text style={styles.optionDescription}>{option.description}</Text>
                    ) : null}
                  </View>
                  {isSelected ? (
                    <Icon color={colors.brand.primary} name="check" size={18} />
                  ) : null}
                </Pressable>
              );
            })}
          </ScrollView>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  sheet: {
    maxHeight: "70%",
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    marginBottom: 12,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  title: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginBottom: 8,
    color: colors.palette.grey[900],
  },
  list: { paddingBottom: 8 },
  empty: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 12,
    color: colors.palette.grey[500],
  },
  option: {
    minHeight: 48,
    paddingHorizontal: 12,
    paddingVertical: 8,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderRadius: 8,
  },
  optionSelected: { backgroundColor: colors.palette.primary[50] },
  optionTexts: { flex: 1 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  optionTextSelected: { ...fontVariants.inter.semiBold, color: colors.brand.deep },
  optionDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  pressed: { opacity: 0.72 },
});
