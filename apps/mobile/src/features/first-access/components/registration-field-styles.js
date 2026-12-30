import { colors } from "@/theme";

// Aparência dos campos do autocadastro nos frames da SPEC-017, aplicada pelo
// `inputContainerStyle` do FormField.

/** Campo recusado: fundo rosado, além da borda vermelha (USR 17.03 a 17.05). */
export const ERROR_FIELD_STYLE = Object.freeze({ backgroundColor: colors.status.dangerBackground });

/** Campo preenchido pelo CEP e travado, com o cadeado (USR 17.08). */
export const LOCKED_FIELD_STYLE = Object.freeze({
  backgroundColor: colors.palette.grey[50],
  borderColor: colors.palette.grey[200],
  borderWidth: 1.5,
});

/** Texto do campo travado (USR 17.08). */
export const LOCKED_FIELD_TEXT_STYLE = Object.freeze({ color: colors.palette.grey[600] });

/** CEP encontrado: borda verde (USR 17.08). */
export const FOUND_FIELD_STYLE = Object.freeze({
  borderColor: colors.frames.successIcon,
  borderWidth: 1.5,
});

/** O estilo do campo recusado, ou nada. */
export function errorFieldStyle(error) {
  return error ? ERROR_FIELD_STYLE : undefined;
}
