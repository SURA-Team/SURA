import { StyleSheet } from "react-native";
import { colors, fontVariants } from "@/theme";

// Selo de situação e chips de perfil nas medidas dos frames de cargo, passados
// por estilo ao `StatusBadge` e ao `Chip`: as outras telas que usam esses
// componentes não mudam (conferência com o Figma de 2026-12-10; o ajuste dos
// componentes no app todo espera a UX/UI).
export const jobTitleTagStyles = StyleSheet.create({
  // "Ativo"/"Inativo" na linha da lista e no topo do detalhe (CARG 07.01 e
  // 07.27): pílula de 20, 8 nas laterais, texto de 11 semibold.
  badge: { minHeight: 20, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { ...fontVariants.inter.semiBold, fontSize: 11, lineHeight: 16 },
  // Perfil no card "Perfis do cargo" do detalhe (CARG 07.27): pílula de 31,
  // 12 nas laterais, texto de 13 médio, roxo.
  roleChip: { paddingVertical: 6, paddingHorizontal: 12, borderRadius: 999 },
  roleChipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  // Perfil no campo do cadastro e na revisão (CARG 07.16 e 07.17): pílula de
  // 20, 8 nas laterais, texto de 11 semibold, roxo.
  roleChipSmall: { paddingVertical: 2, paddingHorizontal: 8, borderRadius: 999 },
  roleChipSmallText: {
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    lineHeight: 16,
    color: colors.brand.primary,
  },
});
