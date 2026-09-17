import { useState } from "react";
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
 * Seleção de valor único, com a lista em uma folha ancorada na base da tela.
 *
 * A folha existe porque o campo nasceu dentro de um formulário rolável e com
 * listas longas — a de estados tem 27 itens. Expandir a lista no lugar criaria
 * uma segunda rolagem no mesmo eixo, difícil de usar. Para listas curtas fora de
 * uma rolagem, `InlineSelect` expande no lugar e evita cobrir a tela.
 *
 * @param {{ label: string, value: unknown }[]} options opções disponíveis.
 * @param {unknown} [value] valor selecionado. Quando não corresponde a nenhuma
 *   opção, o campo mostra o `placeholder`.
 * @param {(value: unknown) => void} [onChange] chamado com o valor escolhido.
 *   A folha fecha em seguida.
 * @param {string} [error] mensagem de erro. Marca o campo como inválido.
 * @param {"field" | "link"} [variant] `field` é o campo com borda dos
 *   formulários. `link` mostra só o rótulo em caixa alta e o valor como texto
 *   de destaque — para escolhas que mudam o que a tela exibe, e não um dado.
 *   Nessa variante o rótulo faz parte da área de toque.
 * @param {object} [style] estilo da área de toque na variante `link` — quem
 *   envolve o campo num cartão passa o cartão aqui, para que tocar em qualquer
 *   parte dele abra a lista.
 */
export default function SelectField({
  label,
  placeholder,
  options = [],
  value,
  onChange,
  error,
  variant = "field",
  style,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const insets = useSafeAreaInsets();
  const selectedOption = options.find((option) => option.value === value);
  const isLink = variant === "link";

  function handleSelect(option) {
    onChange?.(option.value);
    setIsOpen(false);
  }

  const triggerProps = {
    accessibilityLabel: label,
    accessibilityRole: "button",
    accessibilityState: { expanded: isOpen, invalid: Boolean(error) },
    accessibilityValue: { text: selectedOption?.label ?? placeholder },
    onPress: () => setIsOpen(true),
  };

  return (
    <View style={styles.container}>
      {isLink ? (
        <Pressable
          {...triggerProps}
          style={({ pressed }) => [
            styles.linkTrigger,
            style,
            pressed && styles.pressed,
          ]}
        >
          <Text style={styles.linkLabel}>{label}</Text>
          <View style={styles.linkField}>
            <Text
              numberOfLines={1}
              style={[styles.linkValue, !selectedOption && styles.placeholder]}
            >
              {selectedOption?.label ?? placeholder}
            </Text>
            <Icon color={colors.brand.primaryDark} name="arrow-down" size={14} />
          </View>
        </Pressable>
      ) : (
        <>
          <Text style={styles.label}>{label}</Text>

          <Pressable
            {...triggerProps}
            style={({ pressed }) => [
              styles.field,
              error && styles.fieldError,
              pressed && styles.pressed,
            ]}
          >
            <Text
              numberOfLines={1}
              style={[styles.value, !selectedOption && styles.placeholder]}
            >
              {selectedOption?.label ?? placeholder}
            </Text>
            <Icon color={colors.text.subtle} name="arrow-down" size={16} />
          </Pressable>
        </>
      )}

      {error ? (
        <Text accessibilityLiveRegion="polite" style={styles.errorText}>
          {error}
        </Text>
      ) : null}

      <Modal
        animationType="fade"
        onRequestClose={() => setIsOpen(false)}
        statusBarTranslucent
        transparent
        visible={isOpen}
      >
        <Pressable
          accessibilityLabel="Fechar lista"
          onPress={() => setIsOpen(false)}
          style={styles.overlay}
        >
          {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
          <Pressable
            accessibilityRole="menu"
            onPress={() => {}}
            style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 12) }]}
          >
            <View style={styles.handle} />
            <Text style={styles.sheetTitle}>{label}</Text>

            <ScrollView
              bounces={false}
              contentContainerStyle={styles.optionList}
              showsVerticalScrollIndicator={false}
            >
              {options.map((option) => {
                const isSelected = option.value === value;

                return (
                  <Pressable
                    accessibilityRole="menuitem"
                    accessibilityState={{ selected: isSelected }}
                    key={String(option.value)}
                    onPress={() => handleSelect(option)}
                    style={({ pressed }) => [
                      styles.option,
                      isSelected && styles.optionSelected,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Text
                      style={[
                        styles.optionText,
                        isSelected && styles.optionTextSelected,
                      ]}
                    >
                      {option.label}
                    </Text>
                    {isSelected ? (
                      <Icon color={colors.brand.primary} name="check" size={14} />
                    ) : null}
                  </Pressable>
                );
              })}
            </ScrollView>
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  label: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  field: {
    height: 46,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  fieldError: { borderColor: colors.status.dangerBorder },
  value: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    minWidth: 0,
    color: colors.text.input,
  },
  placeholder: { color: colors.text.subtle },
  linkTrigger: { gap: 4 },
  linkLabel: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  linkField: {
    minHeight: 32,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  linkValue: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.brand.primaryDark,
  },
  errorText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
  },
  pressed: { opacity: 0.72 },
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
  sheetTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    marginBottom: 8,
    color: colors.text.input,
  },
  optionList: { paddingBottom: 8 },
  option: {
    minHeight: 48,
    paddingHorizontal: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderRadius: 8,
  },
  optionSelected: { backgroundColor: colors.surface.tintAlt },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.secondary,
  },
  optionTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.primaryVivid,
  },
});
