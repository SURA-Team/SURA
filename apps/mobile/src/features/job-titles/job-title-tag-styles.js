import { StyleSheet } from "react-native";
import { colors, fontVariants } from "@/theme";

// Selo de situação e chips de perfil nas medidas dos frames de cargo, passados
// por estilo ao `StatusBadge` e ao `Chip`: as outras telas que usam esses
// componentes não mudam (conferência com o Figma de 2026-12-10; o ajuste dos
// componentes no app todo espera a UX/UI).
export const jobTitleTagStyles = StyleSheet.create({
  // "Ativo"/"Inativo" na linha da lista e no topo do detalhe (CARG 07.01 e
  // 07.27): ~44 × 20, texto de 11 em negrito.
  badge: { minHeight: 20, paddingHorizontal: 9, paddingVertical: 3, borderRadius: 10 },
  badgeText: { ...fontVariants.inter.bold, fontSize: 11, lineHeight: 14 },
  // Perfil no card "Perfis do cargo" do detalhe (CARG 07.27): ~30 de altura,
  // texto de 13 regular, roxo.
  roleChip: { paddingVertical: 6, paddingHorizontal: 13 },
  roleChipText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.primary,
  },
  // Perfil no campo do cadastro e na revisão (CARG 07.16 e 07.17): ~20 de
  // altura, texto de 11 semibold, roxo.
  roleChipSmall: { paddingVertical: 3, paddingHorizontal: 9, borderRadius: 10 },
  roleChipSmallText: {
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    lineHeight: 14,
    color: colors.brand.primary,
  },
});
