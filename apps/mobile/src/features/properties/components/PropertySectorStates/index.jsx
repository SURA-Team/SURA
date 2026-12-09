import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

/**
 * Carregando, não encontrado, sem permissão, indisponível, offline e erro das
 * telas do setor na propriedade (SPEC-009, PROP 09.07 a 09.13). O não
 * encontrado tem "Voltar à propriedade" (PROP 09.10, casos de borda da spec).
 * Os demais textos seguem o padrão das telas de propriedades até a conferência
 * com os frames da página SPEC 009 do Figma (T055 e T056).
 */
export default function PropertySectorStates({ loadState, onRetry, onBack }) {
  if (loadState === "loading") return <SkeletonList count={3} label="Carregando" />;

  if (loadState === "not-found") {
    return (
      <StateCard
        action={{ label: "Voltar à propriedade", onPress: onBack }}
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
