import { StyleSheet, View } from "react-native";
import SelectField from "@/components/ui/SelectField";
import { colors, shadows } from "@/theme";

/**
 * Cartão para escolher qual parte da tela está à vista — a seção de uma edição,
 * por exemplo.
 *
 * O rótulo aparece em caixa alta e a opção escolhida como texto de destaque;
 * tocar abre a mesma folha de opções do `SelectField`. Não é um campo de
 * formulário: o valor muda o que a tela exibe, não um dado a ser salvo.
 *
 * Quem usa decide o que acontece ao trocar. `onChange` recebe o valor escolhido
 * antes de qualquer mudança, então dá para pedir confirmação e só então trocar.
 *
 * @param {string} label rótulo acima do valor.
 * @param {{ label: string, value: unknown }[]} options opções disponíveis.
 * @param {unknown} value valor selecionado.
 * @param {(value: unknown) => void} onChange chamado com o valor escolhido.
 * @param {string} [placeholder] texto quando nenhuma opção corresponde a `value`.
 */
export default function SectionSelect({
  label,
  options,
  value,
  onChange,
  placeholder = "Selecione",
  style,
}) {
  return (
    <View style={[styles.card, style]}>
      <SelectField
        label={label}
        onChange={onChange}
        options={options}
        placeholder={placeholder}
        value={value}
        variant="link"
      />
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
});
