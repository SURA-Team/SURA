import { router } from "expo-router";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

// Estados das listas e das seleções de Vínculos (seção 5.1 da especificação e
// seção 2 das Mensagens). O título e o subtítulo da tela continuam; só o
// conteúdo é trocado.

/** "Carregando <entidade>…". */
export function LinkLoading({ entity }) {
  return <SkeletonList count={3} label={`Carregando ${entity}…`} />;
}

/** "Não foi possível carregar os <entidade>", com "Tentar novamente". */
export function LinkLoadError({ entity, onRetry }) {
  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description="Verifique sua conexão e tente novamente."
      icon="alert-circle"
      title={`Não foi possível carregar ${entity}`}
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}

/** Sem a permissão de leitura: "…liberar <o acesso>.", com "Voltar ao início". */
export function LinkNoAccess({ access }) {
  return (
    <StateCard
      action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
      description={`Fale com um administrador para liberar ${access}.`}
      icon="lock"
      title="Você não tem acesso a esta área"
    />
  );
}
