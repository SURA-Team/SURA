import { useRef } from "react";
import { StyleSheet, Text, TextInput, View } from "react-native";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import useKeyboardAwareInput from "@/hooks/useKeyboardAwareInput";
import { colors, fontVariants, typography } from "@/theme";

export const FIELD_APPEARANCES = Object.freeze({
  // Cadastro: borda clara (PROP 02.x).
  DEFAULT: "default",
  // Edição: campo já preenchido, com a borda mais escura (PROP 04.x).
  EDIT: "edit",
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
 * @param {"error" | "warning"} [errorTone] "warning" troca o vermelho pelo
 *   destaque de aviso, para recusas que pedem outra ação e não uma correção
 *   de digitação (e-mail com convite pendente, por exemplo).
 * @param {string} [hint] texto de apoio, exibido só quando não há erro.
 * @param {"default" | "info" | "success" | "kept"} [hintTone] `HINT_TONES`.
 *   "info" e "success" mostram a dica com ícone e cor, como o "Buscando o
 *   endereço…" e o "Endereço encontrado" do CEP (USR 03.12 e 03.2); "kept" é a
 *   mudança mantida na revisão do conflito (HIST 12.25).
 * @param {boolean} [locked] valor só para leitura, com cadeado (PROP 04.1).
 * @param {boolean} [optional] mostra "Opcional" à direita do rótulo, como nos
 *   frames do cadastro e da edição de propriedade (SPEC-005, FR-026).
 * @param {"default" | "edit"} [appearance] `FIELD_APPEARANCES`.
 * @param {object} [labelStyle] ajuste do rótulo para frames que o desenham
 *   diferente, como os do envio de arquivo (ARQ 01.03 e 01.04).
 * @param {object} [inputStyle] ajuste da caixa do campo, pelo mesmo motivo.
 * @param {boolean} [disabled] campo que ainda não aceita digitação, com o fundo
 *   cinza, como a hora do prazo antes da data (TAR 35.01).
 */
export const HINT_TONES = Object.freeze({
  DEFAULT: "default",
  INFO: "info",
  SUCCESS: "success",
  KEPT: "kept",
});

const HINT_TONE_STYLES = {
  [HINT_TONES.INFO]: { icon: "alert-circle", color: colors.brand.primary },
  [HINT_TONES.SUCCESS]: { icon: "check", color: colors.status.successText },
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
export function FieldHint({ hint, tone }) {
  const toneStyle = HINT_TONE_STYLES[tone];
  if (!toneStyle) return <Text style={styles.hintText}>{hint}</Text>;

  return (
    <View accessibilityLiveRegion="polite" style={styles.hintRow}>
      <Icon color={toneStyle.color} name={toneStyle.icon} size={toneStyle.iconSize ?? 14} />
      <Text style={[styles.hintText, styles.hintToneText, { color: toneStyle.color }]}>{hint}</Text>
    </View>
  );
}

/** Um campo que não tem dica própria, com a dica abaixo dele; sem dica, só o campo. */
export function HintedField({ hint, hintTone, children }) {
  if (!hint) return children;

  return (
    <View style={styles.container}>
      {children}
      <FieldHint hint={hint} tone={hintTone} />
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
  hint,
  hintTone = HINT_TONES.DEFAULT,
  multiline = false,
  locked = false,
  optional = false,
  disabled = false,
  appearance = FIELD_APPEARANCES.DEFAULT,
  accessibilityState,
  inputRef,
  onFocus,
  style,
  labelStyle,
  inputStyle,
  iconLeft,
  ...textInputProps
}) {
  const internalRef = useRef(null);
  const effectiveRef = inputRef ?? internalRef;
  const handleFocus = useKeyboardAwareInput(effectiveRef, onFocus);

  return (
    <View style={[styles.container, style]}>
      <FieldLabel label={label} optional={optional} style={labelStyle} />

      {locked ? (
        <View
          accessibilityLabel={`${label}: ${value}. Não pode ser alterado.`}
          accessible
          style={[styles.input, styles.locked]}
        >
          <Text numberOfLines={1} style={styles.lockedText}>
            {value}
          </Text>
          <Icon color={colors.palette.grey[500]} name="lock" size={16} />
        </View>
      ) : iconLeft ? (
        // Ícone à esquerda, dentro da borda do campo (ex.: calendário, ARQ 01.33).
        <View
          style={[
            styles.input,
            error && styles.inputError,
            error && errorTone === "warning" && styles.inputWarning,
            disabled && styles.inputDisabled,
          ]}
        >
          <Icon color={colors.palette.grey[500]} name={iconLeft} size={18} />
          <TextInput
            accessibilityLabel={label}
            accessibilityState={{ ...accessibilityState, disabled, invalid: Boolean(error) }}
            onChangeText={onChangeText}
            onFocus={handleFocus}
            placeholder={placeholder}
            placeholderTextColor={colors.palette.grey[500]}
            ref={effectiveRef}
            style={[styles.inputText, styles.inputWithIcon, inputStyle]}
            value={value}
            {...textInputProps}
            editable={disabled ? false : textInputProps.editable}
          />
        </View>
      ) : (
        <TextInput
          accessibilityLabel={label}
          accessibilityState={{ ...accessibilityState, disabled, invalid: Boolean(error) }}
          multiline={multiline}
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
            multiline && styles.inputMultiline,
            error && styles.inputError,
            error && errorTone === "warning" && styles.inputWarning,
            disabled && styles.inputDisabled,
          ]}
          value={value}
          {...textInputProps}
          editable={disabled ? false : textInputProps.editable}
        />
      )}

      {error ? (
        <FieldError message={error} tone={errorTone} />
      ) : hint ? (
        <FieldHint hint={hint} tone={hintTone} />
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

const styles = StyleSheet.create({
  container: { gap: 6 },
  ...fieldStyles,
  inputWithIcon: { flex: 1, height: "100%", padding: 0 },
  hintRow: { flexDirection: "row", alignItems: "center", gap: 6 },
  labelRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  labelText: { flex: 1 },
  optional: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[600],
  },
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
