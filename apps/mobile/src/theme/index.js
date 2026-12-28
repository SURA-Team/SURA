// Ponto único de exportação da camada de design tokens.
// Importe daqui nos componentes: import { colors, fontFamilies } from "../../theme";
import colors from "./colors";
import typography, { fontFamilies, fontVariants } from "./typography";
import shadows from "./shadows";

const theme = {
  colors,
  typography,
  fontFamilies,
  fontVariants,
  shadows,
};

export default theme;
export {
  colors,
  typography,
  fontFamilies,
  fontVariants,
  shadows,
};
