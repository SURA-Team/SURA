import { StyleSheet } from "react-native";
import SelectField from "@/components/ui/SelectField";
import { colors } from "@/theme";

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
  // O cartão é a própria área de toque do campo: tocar em qualquer parte dele,
  // rótulo e margem incluídos, abre a lista.
  return (
    <SelectField
      label={label}
      onChange={onChange}
      options={options}
      placeholder={placeholder}
      style={[styles.card, style]}
      value={value}
      variant="link"
    />
  );
}

const styles = StyleSheet.create({
  // Cartão do "Seção da edição" (PROP 04.1): borda bege e sem sombra.
  card: {
    padding: 16,
    borderWidth: 1,
    borderColor: colors.wireframe.cardBorderWarm,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
});
