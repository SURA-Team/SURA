import { useRef, useState } from "react";
import { Platform, StyleSheet, Text, TextInput, View } from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

export const FIELD_APPEARANCES = Object.freeze({
  // Cadastro: borda clara (PROP 02.x).
  DEFAULT: "default",
  // Edição: campo já preenchido, com a borda mais escura (PROP 04.x).
  EDIT: "edit",
  // Frames das páginas por spec, como CARG 07.14 a 07.21 (SPEC-007, D18) e PROP
  // 05.02 a 05.07: rótulo cinza de 13, campo de raio 12 com texto de 16, ajuda de
  // 13 e erro em #B3261E.
  FRAME: "frame",
});

/**
 * Campo de texto com rótulo, mensagem de erro e texto de apoio.
 *
 * Abaixo do campo aparece o erro ou a dica, nunca os dois: enquanto houver algo
 * errado, a correção é a única informação que interessa ali.
 *
 * Aceita as props nativas do `TextInput` — `keyboardType`, `maxLength`,
 * `autoCapitalize`, `onBlur` e afins chegam direto nele.
 *
 * @param {string} label rótulo acima do campo, em caixa alta, também usado como
 *   `accessibilityLabel` do input.
 * @param {string} [error] mensagem de erro. Marca o campo como inválido.
 * @param {"error" | "warning" | "task"} [errorTone] "warning" troca o vermelho pelo
 *   destaque de aviso, para recusas que pedem outra ação e não uma correção
 *   de digitação (e-mail com convite pendente, por exemplo). "task" é o das
 *   telas de tarefas (TAR 36.22).
 * @param {string} [hint] texto de apoio, exibido só quando não há erro.
 * @param {"default" | "info" | "success" | "kept"} [hintTone] `HINT_TONES`.
 *   "info" e "success" mostram a dica com ícone e cor, como o "Buscando o
 *   endereço…" e o "Endereço encontrado" do CEP (USR 03.12 e 03.2); "kept" é a
 *   mudança mantida na revisão do conflito (HIST 12.25).
 * @param {boolean} [locked] valor só para leitura, com cadeado (PROP 04.1).
 * @param {boolean} [optional] mostra "Opcional" à direita do rótulo, como nos
 *   frames do cadastro e da edição de propriedade (SPEC-005, FR-026).
 * @param {"default" | "edit" | "frame"} [appearance] `FIELD_APPEARANCES`.
 * @param {object} [errorStyle] estilo do campo com erro, por cima do padrão,
 *   como a borda mais grossa e escura dos frames de cargo (CARG 07.19).
 * @param {string} [labelAside] texto curto à direita do rótulo, como "Opcional"
 *   (CARG 07.14).
 * @param {object} [labelStyle] ajuste do rótulo para frames que o desenham
 *   diferente, como os do envio de arquivo (ARQ 01.03 e 01.04).
 * @param {object} [inputStyle] ajuste da caixa do campo, pelo mesmo motivo.
 * @param {object} [frameInputStyle] ajuste da caixa por cima da aparência, quando um
 *   frame a desenha com outra medida, como a descrição do TAR 38.15.
 * @param {boolean} [disabled] campo que ainda não aceita digitação, com o fundo
 *   cinza, como a hora do prazo antes da data (TAR 35.01).
 * @param {string} [icon] nome do `Icon` sobre o campo, à esquerda (TAR 36.17).
 * @param {boolean} [hideLabel] sem o rótulo visível, para campos que o frame
 *   desenha só com o texto de exemplo, como "De" e "Até" (TAR 39.07). `label`
 *   continua sendo o nome do campo para o leitor de tela.
 *   O `iconLeft` desenha o ícone dentro da borda, numa linha com o campo.
 *   O erro e o campo indisponível valem sobre o `inputStyle` (TAR 36.21).
 * @param {boolean} [highlightOnFocus] com foco, a borda fica roxa e mais grossa, sem
 *   mexer no texto nem na altura (TAR 38.15), como no `SearchField`. O erro vale sobre
 *   ela. Não vale para o campo com `iconLeft`.
 * @param {React.ReactNode} [overlay] o que fica por cima da caixa do campo, como o botão
 *   do calendário do `DateField`. A posição dele e o recuo do texto são de quem usa.
 *   Não vale para o campo travado nem para o com `iconLeft`.
 * @param {string} [counter] opcional: contador à direita da linha do erro ou
 *   da dica, como o "14/40" do nome da categoria (SPEC-034, CHAT 34.13 e
 *   34.19). Sem ele, a linha abaixo do campo fica como antes.
 */
export const HINT_TONES = Object.freeze({
  DEFAULT: "default",
  INFO: "info",
  SUCCESS: "success",
  KEPT: "kept",
});

const HINT_TONE_STYLES = {
  [HINT_TONES.INFO]: { icon: "alert-circle", color: colors.brand.primary },
  [HINT_TONES.SUCCESS]: { icon: "check-circle", iconSize: 16, color: colors.status.successText },
  [HINT_TONES.KEPT]: { icon: "check-circle", iconSize: 16, color: colors.status.successText },
};

/**
 * Rótulo do campo, com "Opcional" à direita quando o campo não é obrigatório
 * (SPEC-005, FR-026; frames PROP 05.05 e 13.01).
 */
export function FieldLabel({ label, optional = false, style }) {
  if (!optional) return <Text style={[styles.label, style]}>{label}</Text>;

  return (
    <View style={styles.labelRow}>
      <Text style={[styles.label, styles.labelText, style]}>{label}</Text>
      <Text style={styles.optional}>Opcional</Text>
    </View>
  );
}

/** Dica abaixo do campo; com tom, ganha o ícone e a cor dele. */
export function FieldHint({ hint, tone, appearance = FIELD_APPEARANCES.DEFAULT }) {
  const isFrame = appearance === FIELD_APPEARANCES.FRAME;
  const toneStyle = HINT_TONE_STYLES[tone];
  if (!toneStyle) {
    return <Text style={[styles.hintText, isFrame && frameFieldStyles.hintText]}>{hint}</Text>;
  }

  // PROP 05.07: "Endereço encontrado" em 13, sem negrito.
  const color = isFrame && tone === HINT_TONES.SUCCESS ? colors.frames.successText : toneStyle.color;

  return (
    <View accessibilityLiveRegion="polite" style={styles.hintRow}>
      <Icon color={color} name={toneStyle.icon} size={toneStyle.iconSize ?? 14} />
      <Text
        style={[
          styles.hintText,
          styles.hintToneText,
          isFrame && frameFieldStyles.hintText,
          { color },
        ]}
      >
        {hint}
      </Text>
    </View>
  );
}

/** Um campo que não tem dica própria, com a dica abaixo dele; sem dica, só o campo. */
export function HintedField({ hint, hintTone, appearance, children }) {
  if (!hint) return children;

  return (
    <View style={styles.container}>
      {children}
      <FieldHint appearance={appearance} hint={hint} tone={hintTone} />
    </View>
  );
}

export default function TextField({
  label,
  value,
  onChangeText,
  placeholder,
  error,
  errorTone = "error",
  errorStyle,
  hint,
  labelAside,
  hintTone = HINT_TONES.DEFAULT,
  multiline = false,
  locked = false,
  optional = false,
  disabled = false,
  icon,
  appearance = FIELD_APPEARANCES.DEFAULT,
  counter,
  accessibilityState,
  inputRef,
  onFocus,
  onBlur,
  highlightOnFocus = false,
  style,
  labelStyle,
  inputStyle,
  frameInputStyle,
  overlay,
  iconLeft,
  hideLabel = false,
  ...textInputProps
}) {
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const [isFocused, setIsFocused] = useState(false);
  const handleFocus = useKeyboardAwareInput(effectiveRef, (event) => {
    if (highlightOnFocus) setIsFocused(true);
    onFocus?.(event);
  });
  const handleBlur = (event) => {
    if (highlightOnFocus) setIsFocused(false);
    onBlur?.(event);
  };
  // Quem mostra o erro fora do campo, como o par "De" e "Até" (TAR 39.07), o marca
  // como inválido pelo `accessibilityState`.
  const inputState = {
    ...accessibilityState,
    disabled,
    invalid: Boolean(error || accessibilityState?.invalid),
  };
  const isFrame = appearance === FIELD_APPEARANCES.FRAME;
  const aside = labelAside ?? (isFrame && optional ? "Opcional" : undefined);
  const resolvedLabelStyle = [styles.label, isFrame && frameFieldStyles.label, labelStyle];

  return (
    <View style={[styles.container, style]}>
      {hideLabel ? null : aside ? (
        <View style={[styles.labelRow, isFrame && frameFieldStyles.labelRow]}>
          <Text style={[resolvedLabelStyle, styles.labelFlex]}>{label}</Text>
          <Text style={[styles.labelAside, isFrame && frameFieldStyles.hintText]}>{aside}</Text>
        </View>
      ) : optional ? (
        <FieldLabel label={label} optional style={labelStyle} />
      ) : (
        <Text style={resolvedLabelStyle}>{label}</Text>
      )}

      {locked ? (
        <View
          accessibilityLabel={`${label}: ${value}. Não pode ser alterado.`}
          accessible
          style={[styles.input, styles.locked, isFrame && frameFieldStyles.locked]}
        >
          <Text
            numberOfLines={isFrame ? undefined : 1}
            style={[styles.lockedText, isFrame && frameFieldStyles.lockedText]}
          >
            {value}
          </Text>
          <Icon
            color={isFrame ? colors.text.black : colors.palette.grey[500]}
            name="lock"
            size={isFrame ? 20 : 16}
          />
        </View>
      ) : iconLeft ? (
        // Ícone à esquerda, dentro da borda do campo (ex.: calendário, ARQ 01.33).
        <View
          style={[
            styles.input,
            isFrame && frameFieldStyles.input,
            error && styles.inputError,
            error && errorTone === "warning" && styles.inputWarning,
            isFrame && error && errorTone !== "warning" && frameFieldStyles.inputError,
            isFrame && error && errorTone !== "warning" && frameFieldStyles.inputErrorSingleLine,
            disabled && styles.inputDisabled,
          ]}
        >
          <Icon color={colors.palette.grey[500]} name={iconLeft} size={isFrame ? 20 : 18} />
          <TextInput
            accessibilityLabel={label}
            accessibilityState={inputState}
            onBlur={handleBlur}
            onChangeText={onChangeText}
            onFocus={handleFocus}
            placeholder={placeholder}
            placeholderTextColor={colors.palette.grey[500]}
            ref={effectiveRef}
            style={[
              styles.inputText,
              styles.inputWithIcon,
              inputStyle,
              isFrame && frameFieldStyles.inputText,
              isFrame && disabled && frameFieldStyles.inputTextDisabled,
            ]}
            value={value}
            {...textInputProps}
            editable={disabled ? false : textInputProps.editable}
          />
        </View>
      ) : (
        <View>
          <TextInput
            accessibilityLabel={label}
            accessibilityState={inputState}
            multiline={multiline}
            onBlur={handleBlur}
            onChangeText={onChangeText}
            onFocus={handleFocus}
            placeholder={placeholder}
            placeholderTextColor={colors.palette.grey[500]}
            ref={effectiveRef}
            style={[
              styles.input,
              styles.inputText,
              inputStyle,
              appearance === FIELD_APPEARANCES.EDIT && styles.inputEdit,
              isFrame && frameFieldStyles.input,
              isFrame && frameFieldStyles.inputText,
              multiline && styles.inputMultiline,
              isFrame && multiline && frameFieldStyles.inputMultiline,
              error && styles.inputError,
              error && errorTone === "warning" && styles.inputWarning,
              isFrame && error && errorTone !== "warning" && frameFieldStyles.inputError,
              isFrame && error && errorTone !== "warning" && !multiline && frameFieldStyles.inputErrorSingleLine,
              error && errorTone === "task" && styles.inputTaskError,
              error && errorStyle,
              disabled && styles.inputDisabled,
              isFrame && disabled && frameFieldStyles.inputTextDisabled,
              icon && styles.inputWithIconOverlay,
              highlightOnFocus && styles.inputWithoutOutline,
              frameInputStyle,
            ]}
            value={value}
            {...textInputProps}
            editable={disabled ? false : textInputProps.editable}
          />
          {icon ? (
            <View pointerEvents="none" style={styles.inputIcon}>
              <Icon color={colors.palette.grey[500]} name={icon} size={20} />
            </View>
          ) : null}
          {overlay}
          {isFocused && !error && !disabled ? (
            <View
              pointerEvents="none"
              style={[styles.focusBorder, isFrame && frameFieldStyles.focusBorder]}
              testID="field-focus-border"
            />
          ) : null}
        </View>
      )}

      {counter ? (
        <View style={styles.counterRow}>
          <View style={styles.counterMessage}>
            {error ? (
              <FieldError
                message={error}
                tone={isFrame && errorTone !== "warning" ? FIELD_ERROR_TONES.FRAME : errorTone}
              />
            ) : hint ? (
              <FieldHint appearance={appearance} hint={hint} tone={hintTone} />
            ) : null}
          </View>
          <Text style={styles.counter}>{counter}</Text>
        </View>
      ) : error ? (
        <FieldError
          message={error}
          tone={isFrame && errorTone !== "warning" ? FIELD_ERROR_TONES.FRAME : errorTone}
        />
      ) : hint ? (
        <FieldHint appearance={appearance} hint={hint} tone={hintTone} />
      ) : null}
    </View>
  );
}

export const fieldStyles = StyleSheet.create({
  label: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  input: {
    height: 46,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 8,
    backgroundColor: colors.surface.default,
  },
  inputEdit: { borderColor: colors.palette.grey[400] },
  inputError: { borderColor: colors.wireframe.errorStrong },
  inputWarning: { borderColor: colors.status.warningText },
  inputDisabled: { backgroundColor: colors.palette.grey[100] },
  locked: {
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[100],
  },
  lockedText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.palette.grey[500],
  },
  hintText: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[500],
  },
});

// `FIELD_APPEARANCES.FRAME` (CARG 07.14 a 07.21). Exportado para os campos
// montados à parte, como a escolha de perfis do cadastro de cargo.
export const frameFieldStyles = StyleSheet.create({
  label: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    textTransform: "uppercase",
    color: colors.palette.grey[600],
  },
  // Entrada de 51: 13 em cima e embaixo, texto de 16 e a borda.
  input: { height: 51, paddingHorizontal: 14, borderRadius: 12 },
  inputText: { fontSize: 16, color: colors.palette.grey[900] },
  inputMultiline: {
    height: undefined,
    minHeight: 74,
    paddingTop: 13,
    paddingBottom: 13,
    lineHeight: 23,
  },
  focusBorder: { borderRadius: 12 },
  // Com erro, a borda passa a 2 e soma 2 à altura (51 → 53), sem mexer no
  // recuo do texto (CARG 07.19).
  inputError: { borderWidth: 2, borderColor: colors.frames.error },
  inputErrorSingleLine: { height: 53 },
  // Campo travado: texto cinza 600 sobre o fundo cinza (TAR 36.19).
  inputTextDisabled: { color: colors.palette.grey[600] },
  // Valor só para leitura, com cadeado (PROP 05.07). Como não dá para rolar o
  // texto, o valor comprido quebra a linha e a caixa cresce.
  locked: { height: "auto", minHeight: 51, paddingVertical: 13, borderRadius: 12 },
  lockedText: { fontSize: 16, lineHeight: 23, color: colors.palette.grey[600] },
  // Cabe "COMPLEMENTO" e "Opcional" em meia linha, numa tela de 360.
  labelRow: { gap: 4 },
  hintText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});

const styles = StyleSheet.create({
  container: { gap: 6 },
  ...fieldStyles,
  // Sem o `minWidth`, no navegador o campo estreito tirava a largura do ícone.
  inputWithIcon: { flex: 1, minWidth: 0, height: "100%", padding: 0 },
  hintRow: { flexDirection: "row", alignItems: "center", gap: 6 },
  counterRow: { flexDirection: "row", alignItems: "flex-start", gap: 6 },
  counterMessage: { flex: 1 },
  counter: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
    textAlign: "right",
  },
  labelRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  labelFlex: { flex: 1 },
  labelText: { flex: 1 },
  labelAside: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  optional: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[600],
  },
  inputTaskError: { borderColor: colors.tasks.overdue },
  // Espaço do ícone sobreposto (`icon`, TAR 36.17).
  inputWithIconOverlay: { paddingLeft: 42 },
  inputIcon: { position: "absolute", left: 14, top: 0, bottom: 0, justifyContent: "center" },
  // Por cima da borda do campo: o texto e a altura não mudam ao ganhar o foco.
  focusBorder: {
    ...StyleSheet.absoluteFill,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    borderRadius: 8,
  },
  inputWithoutOutline: Platform.OS === "web" ? { outlineStyle: "none" } : {},
  hintToneText: { ...fontVariants.inter.medium, flex: 1 },
  inputText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  inputMultiline: {
    height: 96,
    paddingTop: 12,
    paddingBottom: 12,
    alignItems: "flex-start",
    textAlignVertical: "top",
  },
});
