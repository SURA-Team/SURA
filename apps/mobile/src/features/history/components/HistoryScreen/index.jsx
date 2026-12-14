import { router } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import { SectorSavedNotice } from "@/features/properties/components/PropertySectorParts";
import { formatLoadMoreLabel } from "@/features/properties/property-list-pages";
import useBackTo from "@/hooks/useBackTo";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { deliverFile } from "@/services/files/deliver-file";
import { HISTORY_EXPORT_LIMIT_REASON } from "@/services/history/history-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";
import {
  EMPTY_HISTORY_FILTERS,
  getDefaultHistoryFilters,
  hasActiveFilters,
  isSameFilters,
  normalizeFilters,
  toHistoryQuery,
} from "../../history-filters";
import { HISTORY_SUBJECTS, formatHistorySummary } from "../../history-presentation";
import useHistoryHeading from "../../use-history-heading";
import useHistoryList, { isOfflineError } from "../../use-history-list";
import HistoryFilterPills from "../HistoryFilterPills";
import HistoryFilterSheet from "../HistoryFilterSheet";
import HistoryTimeline, { HistoryTimelineSkeleton } from "../HistoryTimeline";

const IMMUTABLE_NOTICE = "Os registros do histórico não podem ser alterados nem apagados.";
const EXPORT_FALLBACK_FILE_NAME = "historico-setor.csv";

const EXPORT_ERRORS = Object.freeze({
  default: "Não foi possível exportar o histórico. Nada foi baixado.",
  // Acima do teto de itens (SPEC-012, pesquisa D9), que os frames não desenham.
  limit: "Há eventos demais para um arquivo só. Escolha um período menor e tente novamente.",
});

// Nenhum evento registrado (HIST 12.15 e PROP 09.37), e os textos do registro
// que não existe, os mesmos do detalhe de cada um.
const SUBJECT_TEXTS = Object.freeze({
  [HISTORY_SUBJECTS.PROPERTY]: {
    emptyTitle: "Nenhuma alteração registrada",
    empty: "As alterações desta propriedade aparecem aqui assim que forem feitas.",
    notFoundTitle: "Propriedade não encontrada",
    notFound: "Ela pode ter sido removida ou o link está errado.",
    notFoundAction: "Voltar para propriedades",
  },
  [HISTORY_SUBJECTS.SECTOR]: {
    emptyTitle: "Nenhuma alteração registrada",
    empty: "As alterações deste setor aparecem aqui assim que forem feitas.",
    notFoundTitle: "Setor não encontrado",
    notFound: "Não encontramos este registro. Volte à lista e tente de novo.",
    notFoundAction: "Voltar à lista",
  },
  [HISTORY_SUBJECTS.JOB_TITLE]: {
    emptyTitle: "Nenhuma alteração registrada",
    empty: "As alterações deste cargo aparecem aqui assim que forem feitas.",
    notFoundTitle: "Cargo não encontrado",
    notFound: "Não encontramos este registro. Volte à lista e tente de novo.",
    notFoundAction: "Voltar à lista",
  },
  [HISTORY_SUBJECTS.PROPERTY_SECTOR]: {
    emptyTitle: "Nenhum evento ainda",
    empty:
      "As alterações e trocas de responsáveis deste setor nesta propriedade aparecem aqui.",
    notFoundTitle: "Setor ou propriedade não encontrados",
    notFound: "O setor pode ter sido retirado do tipo desta propriedade.",
    notFoundAction: "Voltar à propriedade",
  },
});

/** Falha numa caixa vermelha clara, com nova tentativa (HIST 12.21 e PROP 09.35). */
function ErrorNotice({ message, onRetry }) {
  return (
    <View accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.error}>
      <Icon color={colors.wireframe.errorText} name="alert-circle" size={20} />
      <View style={styles.errorTexts}>
        <Text style={styles.errorText}>{message}</Text>
        <Pressable
          accessibilityRole="button"
          hitSlop={{ top: 12, bottom: 13, left: 4, right: 12 }}
          onPress={onRetry}
          style={({ pressed }) => [styles.errorAction, pressed && styles.pressed]}
        >
          <Text style={styles.errorActionText}>Tentar novamente</Text>
        </Pressable>
      </View>
    </View>
  );
}

/** Estados sem lista: sem acesso, não encontrado, sem conexão, indisponível e erro. */
function HistoryState({ loadState, texts, onRetry, onHome, onNotFound }) {
  if (loadState === "forbidden") {
    return (
      <StateCard
        action={{ label: "Voltar ao início", onPress: onHome }}
        description="Peça acesso a um administrador para ver o histórico."
        icon="lock"
        title="Você não tem acesso a esta área"
        tone={STATE_CARD_TONES.NEUTRAL}
        variant="frame"
      />
    );
  }
  if (loadState === "not-found") {
    return (
      <StateCard
        action={{ label: texts.notFoundAction, onPress: onNotFound }}
        description={texts.notFound}
        icon="search"
        title={texts.notFoundTitle}
        tone={STATE_CARD_TONES.NEUTRAL}
        variant="frame"
      />
    );
  }

  const isOffline = loadState === "offline";
  const isUnavailable = loadState === "unavailable";

  return (
    <StateCard
      action={{ label: "Tentar novamente", onPress: onRetry }}
      description={
        isOffline
          ? "Não foi possível conectar. Verifique sua internet e tente novamente."
          : isUnavailable
            ? "O sistema não respondeu. Tente novamente em alguns instantes."
            : "Confira sua internet e tente novamente."
      }
      icon="alert"
      title={
        isOffline
          ? "Sem conexão"
          : isUnavailable
            ? "Histórico indisponível agora"
            : "Não foi possível carregar o histórico"
      }
      tone={STATE_CARD_TONES.WARNING}
      variant="frame"
    />
  );
}

/** O filtro aplicado e a consulta dele, calculada uma vez só. */
function appliedOf(filters) {
  return { filters, query: toHistoryQuery(filters) };
}

/**
 * Histórico completo de uma propriedade, de um setor, de um cargo ou de um setor
 * na propriedade (SPEC-012, história 2; HIST 12.08 a 12.21 e PROP 09.30 a 09.41).
 * Só o subtítulo, a consulta, as opções do filtro e a exportação mudam entre elas.
 *
 * Sem `structures.history.read` no alcance do registro, nada é consultado. O
 * servidor continua decidindo: o 403 dele leva ao mesmo estado.
 *
 * @param {string} subject `HISTORY_SUBJECTS`.
 * @param {string | null} heading de quem é o histórico, no subtítulo, como "de Sede
 *   Curitiba"; `null` quando a rota não traz o nome.
 * @param {() => Promise<string | null>} loadHeading lê o registro para o mesmo
 *   texto; memorizada com `useCallback`.
 * @param {{ propertyId?: string }} permissionTarget alvo da permissão: a
 *   propriedade, ou `{}` no setor e no cargo, que só a concessão sem escopo
 *   atende (pesquisa D12).
 * @param {(query: object) => Promise<object>} load consulta uma página; memorizada
 *   com `useCallback`.
 * @param {(filters: object) => Promise<object>} [exportFile] baixa o CSV; sem ela,
 *   a tela não tem "Exportar CSV".
 * @param {string} backPath para onde "Voltar" leva quem chegou por link direto.
 * @param {string} [notFoundPath] destino do botão do registro não encontrado.
 */
export default function HistoryScreen({
  subject,
  heading: routeHeading,
  loadHeading,
  permissionTarget,
  load,
  exportFile,
  backPath,
  notFoundPath = backPath,
}) {
  const leave = useBackTo(backPath);
  const permissions = useUserPermissionsState();
  const canRead = permissions.can(PERMISSIONS.HISTORY_READ, permissionTarget);
  const heading = useHistoryHeading(routeHeading, loadHeading, canRead);
  const [applied, setApplied] = useState(() => appliedOf(getDefaultHistoryFilters(subject)));
  const [isFilterOpen, setIsFilterOpen] = useState(false);
  const list = useHistoryList({ load, query: applied.query, enabled: canRead });

  const [isExporting, setIsExporting] = useState(false);
  const [exportError, setExportError] = useState(null);
  const [notice, setNotice] = useState(null);
  const hideNotice = useCallback(() => setNotice(null), []);
  // O estado só desabilita o botão na próxima renderização: a referência segura
  // o segundo toque.
  const exportingRef = useRef(false);
  const isMountedRef = useRef(true);
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  // A leitura das permissões que falhou é erro, e não falta de permissão.
  const loadState = canRead
    ? list.loadState
    : !permissions.isLoaded
      ? "loading"
      : permissions.hasError
        ? "error"
        : "forbidden";
  const texts = SUBJECT_TEXTS[subject];
  const isForbidden = loadState === "forbidden";
  const isReady = loadState === "ready";
  const isFiltering = hasActiveFilters(applied.filters);
  const isNarrowed = !isSameFilters(applied.filters, getDefaultHistoryFilters(subject));
  const isEmpty = isReady && list.items.length === 0;
  const hasExport = Boolean(exportFile) && !isForbidden && loadState !== "not-found";
  const canExport = isReady && !list.isOffline && (!isEmpty || isFiltering);

  const countEvents = useCallback(
    async (filters) => {
      const { pagination } = await load({
        ...toHistoryQuery(normalizeFilters(filters)),
        page: 1,
        pageSize: 1,
      });
      return pagination.totalItems;
    },
    [load],
  );

  function applyFilters(filters) {
    const next = normalizeFilters(filters);
    setIsFilterOpen(false);
    if (isSameFilters(next, applied.filters)) return;
    setExportError(null);
    setApplied(appliedOf(next));
  }

  /** Volta ao filtro com que a tela abre e, se já era ele, tira também o período. */
  function clearFilters() {
    const defaults = getDefaultHistoryFilters(subject);
    applyFilters(isSameFilters(applied.filters, defaults) ? EMPTY_HISTORY_FILTERS : defaults);
  }

  function retry() {
    if (canRead) list.reload();
    else permissions.reload();
  }

  async function handleExport() {
    if (exportingRef.current) return;
    exportingRef.current = true;
    setIsExporting(true);
    setExportError(null);
    setNotice(null);

    try {
      const file = await exportFile(applied.query);
      await deliverFile({
        bytes: file.bytes,
        fileName: file.fileName ?? EXPORT_FALLBACK_FILE_NAME,
        mimeType: "text/csv",
        uti: "public.comma-separated-values-text",
        dialogTitle: "Histórico do setor",
      });
      if (isMountedRef.current) setNotice("Histórico exportado. O arquivo CSV foi baixado.");
    } catch (error) {
      // Sessão encerrada: o app já foi para o login.
      if (!isMountedRef.current || error?.code === "SESSION_ENDED") return;
      if (isOfflineError(error)) list.setOffline();
      else {
        setExportError(
          error?.details?.reason === HISTORY_EXPORT_LIMIT_REASON
            ? EXPORT_ERRORS.limit
            : EXPORT_ERRORS.default,
        );
      }
    } finally {
      exportingRef.current = false;
      if (isMountedRef.current) setIsExporting(false);
    }
  }

  function renderList() {
    if (loadState === "loading") return <HistoryTimelineSkeleton />;
    if (!isReady) {
      return (
        <HistoryState
          loadState={loadState}
          onHome={() => router.replace("/home")}
          onNotFound={() => router.replace(notFoundPath)}
          onRetry={retry}
          texts={texts}
        />
      );
    }
    if (isEmpty && isFiltering) {
      return (
        <StateCard
          action={{ label: "Limpar filtros", onPress: clearFilters }}
          description="Mude o período ou o tipo de evento."
          icon="search"
          title="Nenhum evento para estes filtros"
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    }
    if (isEmpty) {
      return (
        <StateCard
          description={texts.empty}
          icon="clock-outline"
          title={texts.emptyTitle}
          tone={STATE_CARD_TONES.NEUTRAL}
          variant="frame"
        />
      );
    }

    return (
      <>
        <HistoryTimeline entries={list.items} subject={subject} />
        <View style={styles.more}>
          {/* Com filtro e tudo na tela, sem a contagem (HIST 12.13 e PROP 09.32). */}
          {list.hasMore || !isNarrowed ? (
            <Text style={styles.summary}>
              {formatHistorySummary(list.items.length, list.totalItems)}
            </Text>
          ) : null}
          {list.hasMore ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={formatLoadMoreLabel(list.loadedPages, list.totalItems)}
              loading={list.more === "loading"}
              onPress={list.loadMore}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
          ) : null}
          {list.more === "failed" ? (
            <ErrorNotice
              message="Não foi possível carregar mais itens."
              onRetry={list.loadMore}
            />
          ) : null}
        </View>
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <View style={styles.body}>
        <ScrollView
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          <PageHeading
            onBack={leave}
            subtitle={
              heading
                ? `Alterações ${heading}, da mais recente para a mais antiga.`
                : "Alterações da mais recente para a mais antiga."
            }
            title="Histórico"
            variant="frame"
          />
          {/* Com itens na tela; sem eles, o estado "Sem conexão" ocupa a lista. */}
          {exportFile && isReady && list.isOffline ? (
            <OfflineBanner
              action={{ label: "Tentar novamente", onPress: list.reload }}
              message="Sem internet. Você está vendo os últimos eventos carregados. Exportar volta quando a internet voltar."
            />
          ) : null}
          {exportError && isReady ? (
            <ErrorNotice message={exportError} onRetry={handleExport} />
          ) : null}
          {isForbidden || loadState === "not-found" ? null : (
            <HistoryFilterPills
              filters={applied.filters}
              onChange={applyFilters}
              onOpen={() => setIsFilterOpen(true)}
              subject={subject}
            />
          )}
          {renderList()}
          {isForbidden ? null : <Text style={styles.immutable}>{IMMUTABLE_NOTICE}</Text>}
        </ScrollView>
        <SectorSavedNotice message={notice} onHide={hideNotice} style={styles.notice} />
      </View>

      {hasExport ? (
        <View style={styles.exportBar}>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={!canExport}
            label="Exportar CSV"
            loading={isExporting}
            loadingLabel="Exportando…"
            onPress={handleExport}
            size={BUTTON_SIZES.LARGE}
            style={[styles.button, styles.exportButton]}
            textStyle={styles.buttonText}
          />
        </View>
      ) : null}

      {isFilterOpen ? (
        <HistoryFilterSheet
          filters={applied.filters}
          onApply={applyFilters}
          onClose={() => setIsFilterOpen(false)}
          // O PROP 09.31 não mostra a contagem no botão.
          onCount={
            canRead && subject !== HISTORY_SUBJECTS.PROPERTY_SECTOR ? countEvents : undefined
          }
          subject={subject}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  body: { flex: 1 },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingTop: 11,
    paddingHorizontal: 16,
    paddingBottom: 24,
    gap: 16,
  },
  more: { gap: 10 },
  summary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  button: { borderWidth: 1.5, borderRadius: 12, backgroundColor: colors.surface.default },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  immutable: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  error: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    backgroundColor: colors.palette.red[50],
  },
  errorTexts: { flex: 1, gap: 4 },
  errorText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.wireframe.errorText,
  },
  errorAction: { alignSelf: "flex-start" },
  errorActionText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  // Barra de ação fixa do PROP 09.30.
  exportBar: {
    paddingTop: 13,
    paddingBottom: 28,
    paddingHorizontal: 16,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  exportButton: { width: "100%", maxWidth: 688, alignSelf: "center" },
  // Acima da barra de exportação (PROP 09.34).
  notice: { bottom: 10 },
  pressed: { opacity: 0.7 },
});
