import { router } from "expo-router";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

// Estados das listas e das seleções de Vínculos, com os textos dos frames VINC
// 08.xx (D16 da pesquisa da SPEC-008). O título e o subtítulo da tela
// continuam; só o conteúdo é trocado.

/** "Carregando <entidade>…", com 3 cartões, ou `count`, como os 5 do VINC 02.2. */
export function LinkLoading({ entity, count = 3 }) {
  return <SkeletonList count={count} label={`Carregando ${entity}…`} />;
}

/** "Não foi possível carregar os <entidade>", com "Tentar novamente". */
export function LinkLoadError({ entity, onRetry }) {
  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description="Confira sua internet e tente novamente."
      icon="alert-circle"
      title={`Não foi possível carregar ${entity}`}
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}

/** Sem a permissão de leitura, com "Voltar ao início" (VINC 08.05, 08.17 e 08.28). */
export function LinkNoAccess() {
  return (
    <StateCard
      action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
      description="Peça acesso a um administrador para ver os vínculos."
      icon="lock"
      title="Você não tem acesso a esta área"
    />
  );
}
