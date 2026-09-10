// Fontes carregadas em `src/app/_layout.jsx`.
export const fontFamilies = {
  inter: {
    thin: "Inter_100Thin",
    extraLight: "Inter_200ExtraLight",
    light: "Inter_300Light",
    regular: "Inter_400Regular",
    medium: "Inter_500Medium",
    semiBold: "Inter_600SemiBold",
    bold: "Inter_700Bold",
    extraBold: "Inter_800ExtraBold",
    black: "Inter_900Black",
  },
  montserrat: {
    thin: "Montserrat_100Thin",
    extraLight: "Montserrat_200ExtraLight",
    light: "Montserrat_300Light",
    regular: "Montserrat_400Regular",
    medium: "Montserrat_500Medium",
    semiBold: "Montserrat_600SemiBold",
    bold: "Montserrat_700Bold",
    extraBold: "Montserrat_800ExtraBold",
    black: "Montserrat_900Black",
  },
};

// No Expo Google Fonts a familia e o peso vivem na mesma string, entao cada variante carrega os dois: `fontVariants.montserrat.bold`.
const toVariants = (family) =>
  Object.fromEntries(
    Object.entries(family).map(([weight, fontFamily]) => [weight, { fontFamily }]),
  );

export const fontVariants = {
  inter: toVariants(fontFamilies.inter),
  montserrat: toVariants(fontFamilies.montserrat),
};

// Escala de texto: apenas tamanho e altura de linha. A familia e o peso vem sempre de `fontVariants`, o que permite usar a mesma escala nas duas fontes: { ...typography.h1, ...fontVariants.montserrat.bold }
const h1 = { fontSize: 30, lineHeight: 36 };
const h2 = { fontSize: 28, lineHeight: 34 };
const h3 = { fontSize: 22, lineHeight: 29 };
const h4 = { fontSize: 20, lineHeight: 26 };
const h5 = { fontSize: 18, lineHeight: 24 };
const h6 = { fontSize: 16, lineHeight: 22 };
const p = { fontSize: 14, lineHeight: 20 };

const typography = {
  fontFamilies,
  variants: fontVariants,
  h1,
  h2,
  h3,
  h4,
  h5,
  h6,
  p,
  body: p,
  small: { fontSize: 12, lineHeight: 16 },
  label: {
    fontSize: 12,
    lineHeight: 16,
    letterSpacing: 1.2,
    textTransform: "uppercase",
  },

  // Aliases mantidos para preservar os componentes existentes.
  title: h2,
  heading: h3,
};

export default typography;
