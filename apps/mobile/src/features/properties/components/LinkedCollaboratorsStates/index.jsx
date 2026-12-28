import { router } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { LIST_PHASE } from "@/features/properties/use-paged-search";
import { colors, fontVariants } from "@/theme";

/** As duas listas da transferência: os colaboradores e as propriedades. */
export const TRANSFER_LIST = Object.freeze({
  COLLABORATORS: "collaborators",
  PROPERTIES: "properties",
});

const TEXTS = Object.freeze({
  // PROP 18.04 a 18.09.
  [TRANSFER_LIST.COLLABORATORS]: {
    skeletonRows: 6,
    skeletonSize: 40,
    loading: "Carregando colaboradores…",
    emptyIcon: "users",
    emptyTitle: "Nenhum colaborador nesta propriedade",
    emptyDescription:
      "Não há colaboradores ativos para transferir. Convites pendentes não impedem a inativação.",
    noResultsTitle: "Nenhum colaborador encontrado",
    noResultsDescription: (search) =>
      `Não encontramos colaboradores com "${search}". Quem você já marcou continua marcado.`,
    errorTitle: "Não foi possível carregar os colaboradores",
    forbidden:
      "Você não tem permissão para transferir colaboradores. Fale com o administrador do SURA.",
    unavailable:
      "Não foi possível carregar os colaboradores agora. Tente novamente em alguns instantes.",
  },
  // PROP 18.13 a 18.17 e 18.25.
  [TRANSFER_LIST.PROPERTIES]: {
    skeletonRows: 5,
    skeletonSize: 36,
    loading: "Carregando propriedades…",
    emptyIcon: "building",
    emptyTitle: "Nenhuma propriedade disponível",
    emptyDescription:
      "Não há outra propriedade ativa que você possa usar para receber os colaboradores.",
    noResultsTitle: "Nenhuma propriedade encontrada",
    noResultsDescription: (search) => `Nenhuma propriedade ativa corresponde a "${search}".`,
    errorTitle: "Não foi possível carregar as propriedades",
    forbidden: "Você não tem permissão para transferir para outras propriedades.",
    unavailable:
      "Não foi possível carregar as propriedades agora. Tente novamente em alguns instantes.",
  },
});

/** Linhas em esqueleto; `framed` as põe no próprio cartão (PROP 18.04 e 18.13). */
export function TransferListSkeleton({ subject, framed = false }) {
  const texts = TEXTS[subject];
  const square = { width: texts.skeletonSize, height: texts.skeletonSize };

  return (
    <View
      accessibilityLabel={texts.loading}
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.loading}
    >
      <View importantForAccessibility="no-hide-descendants" style={framed && styles.frame}>
        {Array.from({ length: texts.skeletonRows }, (_, index) => (
          <View key={index} style={[styles.row, index > 0 && styles.divided]}>
            <View style={[styles.square, square]} />
            <View style={styles.lines}>
              <View style={styles.lineStrong} />
              <View style={styles.lineSoft} />
            </View>
          </View>
        ))}
      </View>
      <Text style={styles.caption}>{texts.loading}</Text>
    </View>
  );
}

/**
 * Estados das duas listas da transferência de colaboradores (SPEC-018, FR-013):
 * carregando, vazio, sem resultados, erro, sem permissão e serviço indisponível.
 * A falta de conexão é uma faixa, que fica com quem mostra a lista (PROP 18.10 e
 * 18.26). O 404 usa o cartão das outras telas de propriedades.
 *
 * @param {string} state `LIST_PHASE` ou o estado da falha.
 */
export default function LinkedCollaboratorsStates({ subject, state, search, onRetry, onClearSearch }) {
  const texts = TEXTS[subject];

  switch (state) {
    case LIST_PHASE.LOADING:
      return <TransferListSkeleton framed subject={subject} />;
    case LIST_PHASE.EMPTY:
      return (
        <StateCard
          description={texts.emptyDescription}
          icon={texts.emptyIcon}
          title={texts.emptyTitle}
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    case LIST_PHASE.NO_RESULTS:
      return (
        <StateCard
          action={{ label: "Limpar busca", onPress: onClearSearch }}
          description={texts.noResultsDescription(search)}
          icon="search"
          title={texts.noResultsTitle}
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    case "unavailable":
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: onRetry }}
          description={texts.unavailable}
          icon="alert-triangle"
          title="Serviço indisponível no momento"
          tone={STATE_CARD_TONES.WARNING}
          variant="frame"
        />
      );
    case "forbidden":
      return (
        <StateCard
          action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
          description={texts.forbidden}
          icon="lock"
          title="Você não tem acesso a esta área"
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    case "not-found":
      return (
        <StateCard
          action={{ label: "Voltar para propriedades", onPress: () => router.replace("/properties") }}
          description="Ela pode ter sido removida ou o link está errado."
          icon="building"
          title="Propriedade não encontrada"
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    default:
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: onRetry }}
          description="Confira sua internet e tente novamente."
          icon="alert-triangle"
          title={texts.errorTitle}
          tone={STATE_CARD_TONES.WARNING}
          variant="frame"
        />
      );
  }
}

const styles = StyleSheet.create({
  loading: { gap: 16 },
  frame: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  row: { minHeight: 64, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  divided: { borderTopWidth: 1, borderTopColor: colors.palette.grey[200] },
  square: { borderRadius: 10, backgroundColor: colors.palette.grey[200] },
  lines: { flex: 1, gap: 8, overflow: "hidden" },
  lineStrong: {
    width: 200,
    maxWidth: "100%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[200],
  },
  lineSoft: {
    width: 130,
    maxWidth: "100%",
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.wireframe.skeletonSoft,
  },
  caption: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
});
