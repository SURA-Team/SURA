import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";

// Textos dos estados de cada tela (página SPEC 009 do Figma): o detalhe do setor
// (PROP 09.07 a 09.11) e o "Ver todos" (PROP 09.42 a 09.46).
const TEXTS = Object.freeze({
  sector: {
    loading: "Carregando o setor…",
    errorTitle: "Não foi possível carregar o setor",
  },
  collaborators: {
    loading: "Carregando colaboradores…",
    errorTitle: "Não foi possível carregar os colaboradores",
  },
});

/**
 * Carregando, não encontrado, sem permissão, indisponível, offline e erro das
 * telas do setor na propriedade (SPEC-009, PROP 09.07 a 09.11 e 09.42 a 09.46).
 * O não encontrado tem "Voltar à propriedade" (PROP 09.10), e o sem permissão,
 * "Voltar ao início" (PROP 09.11). Sem conexão e sem dados carregados antes,
 * que os frames não desenham, segue o padrão das telas de propriedades; com
 * dados, a tela mostra a faixa do PROP 09.13 sobre eles.
 *
 * @param {"sector" | "collaborators"} [subject] a tela: o detalhe ou o "Ver todos".
 * @param {() => void} [onHome] "Voltar ao início"; sem ela, `onBack`.
 */
export default function PropertySectorStates({ loadState, onRetry, onBack, onHome, subject = "sector" }) {
  const texts = TEXTS[subject] ?? TEXTS.sector;

  if (loadState === "loading") return <SkeletonList count={3} label={texts.loading} />;

  if (loadState === "not-found") {
    return (
      <StateCard
        variant="frame"
        action={{ label: "Voltar à propriedade", onPress: onBack }}
        description="O setor pode ter sido retirado do tipo desta propriedade."
        icon="search"
        title="Setor ou propriedade não encontrados"
        tone={STATE_CARD_TONES.NEUTRAL}
      />
    );
  }

  if (loadState === "forbidden") {
    return (
      <StateCard
        variant="frame"
        action={{ label: "Voltar ao início", onPress: onHome ?? onBack }}
        description="Peça acesso a um administrador para ver esta propriedade."
        icon="lock"
        title="Você não tem acesso a esta área"
        tone={STATE_CARD_TONES.NEUTRAL}
      />
    );
  }

  if (loadState === "offline") {
    return (
      <StateCard
        variant="frame"
        action={{ label: "Tentar novamente", onPress: onRetry }}
        description="Não foi possível conectar. Verifique sua internet e tente novamente."
        icon="alert-triangle"
        title="Sem conexão"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  if (loadState === "unavailable") {
    return (
      <StateCard
        variant="frame"
        action={{ label: "Tentar novamente", onPress: onRetry }}
        description="O serviço está indisponível no momento. Tente novamente em instantes."
        icon="alert-triangle"
        title="Serviço indisponível"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  return (
    <StateCard
      variant="frame"
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description="Confira sua internet e tente novamente."
      icon="alert-triangle"
      title={texts.errorTitle}
      tone={STATE_CARD_TONES.WARNING}
    />
  );
}
