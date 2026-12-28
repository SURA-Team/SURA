import { Pressable, StyleSheet, Text, View } from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { fieldStyles, frameFieldStyles } from "@/components/ui/TextField";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Escolha de vários valores numa lista curta, com uma caixa de seleção por
 * opção.
 *
 * @param {{ label: string, value: string, description?: string }[]} options
 * @param {string[]} values valores marcados.
 * @param {(value: string) => void} onToggle marca ou desmarca o valor.
 * @param {string} [error] mensagem de erro do grupo.
 * @param {boolean} [single] um valor só, com botões de opção: `onToggle`
 *   recebe o valor escolhido, e quem usa troca a escolha.
 */
export default function CheckboxGroup({ label, options, values, onToggle, error, single = false }) {
  return (
    <View
      accessibilityLabel={label}
      accessibilityRole={single ? "radiogroup" : "list"}
      style={styles.container}
    >
      <Text style={[fieldStyles.label, frameFieldStyles.label, styles.label]}>{label}</Text>

      {options.map((option) => {
        const checked = values.includes(option.value);

        return (
          <Pressable
            accessibilityLabel={option.label}
            accessibilityRole={single ? "radio" : "checkbox"}
            accessibilityState={{ checked }}
            key={option.value}
            onPress={() => onToggle(option.value)}
            style={({ pressed }) => [styles.option, pressed && styles.pressed]}
          >
            {single ? (
              <View style={styles.radio}>
                {checked ? <View style={styles.radioDot} /> : null}
              </View>
            ) : (
              <View style={[styles.box, checked && styles.boxChecked]}>
                {checked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
              </View>
            )}
            <View style={styles.texts}>
              <Text style={styles.optionText}>{option.label}</Text>
              {option.description ? (
                <Text style={styles.description}>{option.description}</Text>
              ) : null}
            </View>
          </Pressable>
        );
      })}

      {error ? <FieldError message={error} tone={FIELD_ERROR_TONES.FRAME} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 4 },
  label: { marginBottom: 4 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.brand.primary },
  radio: {
    width: 22,
    height: 22,
    borderRadius: 11,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  radioDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.brand.primary,
  },
  texts: { flex: 1, gap: 2 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.primary,
  },
  description: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
});
