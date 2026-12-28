import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import OptionSheet from "@/components/ui/OptionSheet";
import {
  FIELD_APPEARANCES,
  FieldLabel,
  fieldStyles,
  frameFieldStyles,
} from "@/components/ui/TextField";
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
 * @param {() => void} [onOpen] chamado no toque, no lugar de abrir a folha do
 *   campo, para quem mostra a própria lista, como o cargo do convite (USR 15.20).
 * @param {boolean} [expanded] com `onOpen`, se a lista de quem chama está aberta,
 *   para o leitor de tela.
 * @param {string} [error] mensagem de erro. Marca o campo como inválido.
 * @param {"field" | "link"} [variant] `field` é o campo com borda dos
 *   formulários. `link` mostra só o rótulo em caixa alta e o valor como texto
 *   de destaque — para escolhas que mudam o que a tela exibe, e não um dado.
 *   Nessa variante o rótulo faz parte da área de toque.
 * @param {"default" | "edit" | "frame"} [appearance] `FIELD_APPEARANCES`, com o
 *   mesmo visual do `TextField` em cada uma.
 * @param {object} [style] estilo da área de toque na variante `link` — quem
 *   envolve o campo num cartão passa o cartão aqui, para que tocar em qualquer
 *   parte dele abra a lista.
 * @param {object} [labelStyle] estilo do rótulo na variante `field`, para a
 *   tela que segue um frame com outro rótulo (Vínculos, VINC 05.2).
 * @param {object} [fieldStyle] estilo da caixa na variante `field`.
 * @param {object} [valueStyle] estilo do texto escolhido na variante `field`.
 * @param {boolean} [wrapValue] na aparência `frame`, o valor comprido quebra a linha
 *   e a caixa cresce, em vez de terminar com reticências. Para campo de meia linha,
 *   em que "Rio Grande do Norte" e "Rio Grande do Sul" ficariam iguais (PROP 05.07).
 */
export default function SelectField({
  label,
  placeholder,
  options = [],
  value,
  onChange,
  onOpen,
  expanded,
  error,
  variant = "field",
  appearance = FIELD_APPEARANCES.DEFAULT,
  optional = false,
  style,
  labelStyle,
  fieldStyle,
  valueStyle,
  wrapValue = false,
}) {
  const [isOpen, setIsOpen] = useState(false);
  const selectedOption = options.find((option) => option.value === value);
  const isLink = variant === "link";
  const isFrame = appearance === FIELD_APPEARANCES.FRAME;

  function handleSelect(option) {
    onChange?.(option.value);
    setIsOpen(false);
  }

  const triggerProps = {
    accessibilityLabel: label,
    accessibilityRole: "button",
    accessibilityState: { expanded: expanded ?? isOpen, invalid: Boolean(error) },
    accessibilityValue: { text: selectedOption?.label ?? placeholder },
    onPress: onOpen ?? (() => setIsOpen(true)),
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
            <Icon color={colors.brand.deep} name="chevron-down" size={12} />
          </View>
        </Pressable>
      ) : (
        <>
          <FieldLabel
            label={label}
            optional={optional}
            style={[isFrame && frameFieldStyles.label, labelStyle]}
          />

          <Pressable
            {...triggerProps}
            style={({ pressed }) => [
              styles.field,
              appearance === FIELD_APPEARANCES.EDIT && fieldStyles.inputEdit,
              isFrame && frameFieldStyles.input,
              fieldStyle,
              error && styles.fieldError,
              isFrame && error && [frameFieldStyles.inputError, frameFieldStyles.inputErrorSingleLine],
              isFrame && wrapValue && styles.fieldWrap,
              pressed && styles.pressed,
            ]}
          >
            <Text
              numberOfLines={isFrame && wrapValue ? undefined : 1}
              style={[
                styles.value,
                isFrame && styles.valueFrame,
                valueStyle,
                !selectedOption && styles.placeholder,
              ]}
            >
              {selectedOption?.label ?? placeholder}
            </Text>
            <Icon
              color={isFrame ? colors.palette.grey[500] : colors.palette.grey[600]}
              name="chevron-down"
              size={isFrame ? 20 : 16}
            />
          </Pressable>
        </>
      )}

      <FieldError message={error} tone={isFrame ? FIELD_ERROR_TONES.FRAME : undefined} />

      <OptionSheet
        onClose={() => setIsOpen(false)}
        onSelect={handleSelect}
        options={options}
        title={label}
        value={value}
        visible={isOpen}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 6 },
  label: fieldStyles.label,
  field: fieldStyles.input,
  fieldError: fieldStyles.inputError,
  // 13 em cima e embaixo do texto de 23, mais a borda: os 51 do campo de uma linha.
  fieldWrap: { height: "auto", paddingVertical: 13 },
  value: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    minWidth: 0,
    color: colors.palette.grey[800],
  },
  valueFrame: { ...frameFieldStyles.inputText, lineHeight: 23 },
  placeholder: { color: colors.palette.grey[500] },
  // Variante `link` (SectionSelect), como o "Seção da edição" do PROP 04.1.
  linkTrigger: { gap: 4 },
  linkLabel: fieldStyles.label,
  linkField: {
    minHeight: 20,
    flexDirection: "row",
    alignItems: "center",
    gap: 2,
  },
  linkValue: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.brand.deep,
  },
  pressed: { opacity: 0.72 },
});
