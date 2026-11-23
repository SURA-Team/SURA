import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

/** Carregando, não encontrado e erro das telas do setor na propriedade. */
export default function PropertySectorStates({ loadState, onRetry, onBack }) {
  if (loadState === "loading") return <SkeletonList count={3} label="Carregando" />;

  if (loadState === "not-found") {
    return (
      <StateCard
        action={{ label: "Voltar", onPress: onBack }}
        description="Não encontramos este registro. Volte à lista e tente de novo."
        icon="building"
        title="Setor não encontrado"
      />
    );
  }

  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description="Verifique sua conexão e tente novamente."
      icon="alert-circle"
      title="Não foi possível carregar o setor"
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}
