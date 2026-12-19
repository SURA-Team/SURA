import { StyleSheet } from "react-native";
import { fontVariants } from "@/theme";

// Faixa sem conexão das telas de tarefas (TAR 36.09 e 36.16): recuo 14/12, 10
// entre o ícone e o texto, o ícone no alto e o texto Medium 13/19. Vai nas props
// `style` e `textStyle` do `OfflineBanner`, que no Chat fica como está.
export const taskOfflineBannerStyles = StyleSheet.create({
  banner: {
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  text: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
});
