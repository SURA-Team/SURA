import { StyleSheet, View, useWindowDimensions } from "react-native";
import Icon from "@/components/ui/Icon";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { colors } from "@/theme";
import CalendarButton from "./CalendarButton";

/** Lado do ícone: cada frame desenha de um jeito. */
export const CALENDAR_SIDES = Object.freeze({
  // USR 15.06 e 15.18, CHAT 33.05 e HIST 12.17.
  RIGHT: "right",
  // ARQ 01.33 e 02.29, TAR 35.01.
  LEFT: "left",
});

// "dd/mm/aaaa" em letra 16.
const DATE_TEXT_WIDTH = 95;
// O ícone, os espaços e a borda do campo.
const FIELD_CHROME = 58;

/**
 * Lugar de um campo com ícone que divide a linha com outro: o texto, de `textWidth` em
 * letra 16, cabe inteiro, e a sobra é repartida. Numa linha com `flexWrap`, quando os dois
 * não cabem, ficam um embaixo do outro.
 */
export function pairedFieldStyle(textWidth, fontScale) {
  return {
    flexGrow: 1,
    flexShrink: 1,
    flexBasis: FIELD_CHROME + textWidth * fontScale,
    minWidth: 0,
  };
}

/**
 * Campo de data: a pessoa digita ou toca no ícone e escolhe no calendário do
 * celular (AJUSTE-031). Na web, o ícone é só enfeite. A data escolhida chega em
 * `onChangeText` como `dd/mm/aaaa`, igual à digitada; a máscara, a validação e a
 * mensagem de erro são de quem usa.
 *
 * As outras propriedades, como `error`, `hint` e `placeholder`, são as do
 * `TextField`.
 *
 * @param {string} label rótulo acima do campo.
 * @param {string} [accessibilityLabel] nome do campo para o leitor de tela, se
 *   for outro.
 * @param {string} [calendarLabel] nome do botão do calendário para o leitor de tela.
 * @param {"right" | "left"} [calendarSide] `CALENDAR_SIDES`.
 * @param {() => { minimumDate?: Date, maximumDate?: Date }} [getLimits] limites do
 *   calendário, quando a regra do campo tem limites. Quem digita é conferido pela
 *   validação de quem usa.
 * @param {boolean} [invalid] borda vermelha sem mensagem, quando o erro é um só para
 *   o par "De" e "Até" (USR 15.08 e HIST 12.17).
 * @param {boolean} [fullWidth] ocupa a linha inteira. Sem ele, o campo divide a linha
 *   por igual com a outra data do par.
 * @param {object} [style] ajuste da divisão da linha, como a do prazo, ao lado da hora.
 */
export default function DateField({
  label,
  accessibilityLabel = label,
  calendarLabel = `Abrir o calendário: ${accessibilityLabel}`,
  calendarSide = CALENDAR_SIDES.RIGHT,
  disabled = false,
  editable = true,
  fullWidth = false,
  getLimits,
  invalid = false,
  onChangeText,
  style,
  value,
  ...textFieldProps
}) {
  const { fontScale } = useWindowDimensions();
  const isLeft = calendarSide === CALENDAR_SIDES.LEFT;

  return (
    <View style={fullWidth ? null : [pairedFieldStyle(DATE_TEXT_WIDTH, fontScale), style]}>
      <TextField
        accessibilityLabel={accessibilityLabel}
        accessibilityState={{ invalid }}
        appearance={FIELD_APPEARANCES.FRAME}
        disabled={disabled}
        editable={editable}
        frameInputStyle={[
          isLeft ? styles.inputIconLeft : styles.inputIconRight,
          invalid && styles.inputInvalid,
        ]}
        keyboardType="number-pad"
        label={label}
        maxLength={10}
        onChangeText={onChangeText}
        overlay={
          <CalendarButton
            accessibilityLabel={calendarLabel}
            disabled={disabled || !editable}
            getLimits={getLimits}
            onPick={onChangeText}
            style={[styles.calendar, isLeft ? styles.calendarLeft : styles.calendarRight]}
            value={value}
          >
            <Icon color={colors.palette.grey[500]} name="calendar" size={20} />
          </CalendarButton>
        }
        placeholder="dd/mm/aaaa"
        value={value}
        {...textFieldProps}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  // O texto fica a 8 do ícone.
  inputIconLeft: { paddingLeft: 42 },
  inputIconRight: { paddingRight: 42 },
  // Entrada com erro dos frames: 53 de altura, com a borda de 2 (USR 15.23).
  inputInvalid: { height: 53, borderWidth: 2, borderColor: colors.frames.error },
  // A área de toque: 44 de largura e a altura do campo, com o ícone a 15 da ponta.
  calendar: { position: "absolute", top: 0, bottom: 0, width: 44, justifyContent: "center" },
  calendarLeft: { left: 0, paddingLeft: 15, alignItems: "flex-start" },
  calendarRight: { right: 0, paddingRight: 15, alignItems: "flex-end" },
});
