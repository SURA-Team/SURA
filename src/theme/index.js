// Ponto único de exportação da camada de design tokens.
// Importe daqui nos componentes: import { colors, fontFamilies } from "../../theme";
import colors from "./colors";
import typography, { fontFamilies, fontVariants } from "./typography";
import spacing from "./spacing";
import radii from "./radii";
import shadows from "./shadows";

const theme = {
  colors,
  typography,
  fontFamilies,
  fontVariants,
  spacing,
  radii,
  shadows,
};

export default theme;
export {
  colors,
  typography,
  fontFamilies,
  fontVariants,
  spacing,
  radii,
  shadows,
};
