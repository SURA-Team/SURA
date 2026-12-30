import { colors } from "@/theme";

/** Espaço acima e abaixo da marca nas telas com painel (AUTH 02 e USR 17.01). */
export const BRAND_SPACE = Object.freeze({ top: 20, bottom: 36 });

/** Altura da marca com a letra no tamanho normal: vale até ela ser medida. */
export const BRAND_HEIGHT = 49;

/**
 * Onde começa o painel que fica por cima da tela: logo abaixo da marca. A área
 * segura entra na conta porque a posição absoluta não a considera.
 */
export function entryPanelTop({ safeAreaTop, brandHeight }) {
  return safeAreaTop + BRAND_SPACE.top + brandHeight + BRAND_SPACE.bottom;
}

/** Aparência do painel claro das telas de entrada. */
export const entryPanelStyle = Object.freeze({
  overflow: "hidden",
  borderTopLeftRadius: 28,
  borderTopRightRadius: 28,
  backgroundColor: colors.background.default,
  // `boxShadow`, e não `shadow*`: no iOS, `overflow: "hidden"` corta a outra.
  boxShadow: "0px -8px 28px rgba(10, 5, 56, 0.16)",
});
