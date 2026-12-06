import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

/**
 * Carregando, não encontrado, sem permissão, indisponível, offline e erro das
 * telas do setor na propriedade (SPEC-009, "Estados de cada tela"). Os frames
 * só desenham o estado preenchido: estes seguem o padrão e os textos das telas
 * de propriedades, até a UX/UI validar os textos.
 */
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

  if (loadState === "forbidden") {
    return (
      <StateCard
        action={{ label: "Voltar", onPress: onBack }}
        description="Fale com um administrador para liberar a visualização de propriedades."
        icon="lock"
        title="Você não tem acesso a esta área"
      />
    );
  }

  if (loadState === "offline") {
    return (
      <StateCard
        action={{ label: "Tentar novamente", onPress: onRetry }}
        description="Não foi possível conectar. Verifique sua internet e tente novamente."
        icon="alert-circle"
        title="Sem conexão"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  if (loadState === "unavailable") {
    return (
      <StateCard
        action={{ label: "Tentar novamente", onPress: onRetry }}
        description="O serviço está indisponível no momento. Tente novamente em instantes."
        icon="alert-circle"
        title="Serviço indisponível"
        tone={STATE_CARD_TONES.WARNING}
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
