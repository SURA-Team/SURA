import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchFilterBar from "@/components/ui/SearchFilterBar";
import AppliedFilterChips from "@/features/files/components/AppliedFilterChips";
import FileCard from "@/features/files/components/FileCard";
import FileFilterPanel from "@/features/files/components/FileFilterPanel";
import FileStateMessage from "@/features/files/components/FileStateMessage";
import {
  EMPTY_FILE_FILTERS,
  describeAppliedFilters,
  isListNarrowed,
  removeAppliedFilter,
  toSearchParams,
} from "@/features/files/file-list-model";
import { findUploaderName } from "@/features/files/file-presentation";
import useFileServiceContext from "@/features/files/useFileServiceContext";
import useFileUploaderOptions from "@/features/files/useFileUploaderOptions";
import useHardwareBack from "@/hooks/useHardwareBack";
import { searchFiles } from "@/services/files/files-service";
import { colors, fontVariants, typography } from "@/theme";

const SEARCH_DEBOUNCE_MS = 300;

/** Lista e busca de arquivos (FEAT-ARQ-007, frames ARQ 01). */
export default function FilesScreen() {
  const insets = useSafeAreaInsets();
  const context = useFileServiceContext();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [filtersVisible, setFiltersVisible] = useState(false);
  const [draftFilters, setDraftFilters] = useState(EMPTY_FILE_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILE_FILTERS);
  const [filterErrors, setFilterErrors] = useState({});
  const [response, setResponse] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const uploaderOptions = useFileUploaderOptions(context);
  // Só a consulta mais recente atualiza a tela.
  const latestRequestRef = useRef(0);

  // A página volta à primeira junto do novo termo, e não a cada tecla: assim
  // não sai uma consulta da página 1 com o termo anterior.
  useEffect(() => {
    if (search === debouncedSearch) return undefined;

    const timeoutId = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, SEARCH_DEBOUNCE_MS);
    return () => clearTimeout(timeoutId);
  }, [debouncedSearch, search]);

  // Devolve quem descarta a resposta, para a consulta de uma busca antiga não
  // sobrescrever a da atual. Cada chamada, inclusive "Tentar novamente",
  // invalida as anteriores.
  const loadFiles = useCallback(() => {
    const requestId = latestRequestRef.current + 1;
    latestRequestRef.current = requestId;
    const isCurrent = () => latestRequestRef.current === requestId;
    const { params } = toSearchParams(appliedFilters);
    setIsLoading(true);
    setLoadError(null);

    searchFiles({ page, search: debouncedSearch.trim(), ...params }, context)
      .then((nextResponse) => {
        if (isCurrent()) setResponse(nextResponse);
      })
      .catch((error) => {
        if (isCurrent()) setLoadError(error ?? new Error());
      })
      .finally(() => {
        if (isCurrent()) setIsLoading(false);
      });

    return () => {
      if (isCurrent()) latestRequestRef.current += 1;
    };
  }, [appliedFilters, context, debouncedSearch, page]);

  // Recarrega a cada foco: ao voltar do envio, a lista precisa refletir o
  // arquivo liberado.
  useFocusEffect(loadFiles);

  const handleHardwareBack = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/home");
    return true;
  }, []);

  useHardwareBack(handleHardwareBack);

  function handleFilterChange(key, value) {
    setDraftFilters((current) => ({ ...current, [key]: value }));
    if (key === "uploadedFrom" || key === "uploadedTo") setFilterErrors({});
  }

  function applyFilters(nextFilters) {
    setDraftFilters(nextFilters);
    setAppliedFilters(nextFilters);
    setFilterErrors({});
    setPage(1);
  }

  function handleApplyFilters() {
    const result = toSearchParams(draftFilters);
    if (result.errors) {
      setFilterErrors(result.errors);
      return;
    }
    applyFilters({ ...draftFilters });
    setFiltersVisible(false);
  }

  function handleClearSearchAndFilters() {
    setSearch("");
    setDebouncedSearch("");
    applyFilters(EMPTY_FILE_FILTERS);
  }

  const isForbidden = loadError?.code === "FORBIDDEN";
  const isNarrowed = isListNarrowed(debouncedSearch, appliedFilters);
  const items = response?.items ?? [];

  if (isForbidden) {
    return (
      <View style={styles.screen}>
        <View style={styles.content}>
          <FileStateMessage
            action={{
              label: "Voltar ao início",
              onPress: () => router.replace("/home"),
            }}
            description="Fale com um administrador para liberar a consulta de arquivos da rede."
            iconName="lock"
            title="Você não tem acesso aos arquivos"
          />
        </View>
      </View>
    );
  }

  function renderResult() {
    if (isLoading) {
      return (
        <View style={styles.loadingContainer}>
          <Loading accessibilityLabel="Carregando arquivos" />
          <Text style={styles.loadingText}>Carregando arquivos…</Text>
        </View>
      );
    }

    if (loadError || !response) {
      return (
        <FileStateMessage
          action={{
            label: "Tentar novamente",
            onPress: loadFiles,
          }}
          description="Verifique sua conexão e tente novamente."
          iconName="alert-circle"
          title="Não foi possível carregar os arquivos"
          tone="warning"
        />
      );
    }

    if (items.length === 0 && isNarrowed) {
      const term = debouncedSearch.trim();
      return (
        <FileStateMessage
          action={{ label: "Limpar busca", onPress: handleClearSearchAndFilters }}
          description={
            term
              ? `Não encontramos arquivos para “${term}”. Revise a busca ou limpe os filtros.`
              : "Não encontramos arquivos com os filtros aplicados. Revise a busca ou limpe os filtros."
          }
          iconName="search"
          title="Nenhum arquivo encontrado"
        />
      );
    }

    if (items.length === 0) {
      return (
        <FileStateMessage
          action={{
            buttonStyle: BUTTON_STYLES.PRIMARY,
            label: "Enviar arquivo",
            onPress: () => router.push("/files/upload"),
          }}
          description="Envie o primeiro documento para que ele fique disponível para a rede."
          iconName="file"
          title="Nenhum arquivo enviado ainda"
        />
      );
    }

    return (
      <>
        <View style={styles.listHeader}>
          <Text style={styles.listTitle}>Arquivos da rede</Text>
          <Text style={styles.listCount}>
            {items.length} {items.length === 1 ? "exibido" : "exibidos"}
          </Text>
        </View>
        <View style={styles.list}>
          {items.map((file) => (
            <FileCard
              file={file}
              key={file.id}
              uploaderName={findUploaderName(file, uploaderOptions)}
              onPress={() => router.push(`/files/${encodeURIComponent(file.id)}`)}
            />
          ))}
        </View>
        <Pagination
          {...response.pagination}
          itemLabel="arquivos"
          onPageChange={setPage}
        />
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        <ScreenHeader
          subtitle="Consulte, pesquise e envie documentos da rede."
          title="Arquivos"
        />
        <SearchFilterBar
          filtersVisible={filtersVisible}
          onChangeText={setSearch}
          onFilterPress={() => setFiltersVisible((visible) => !visible)}
          placeholder="Buscar arquivo"
          value={search}
        />
        {filtersVisible ? (
          <FileFilterPanel
            errors={filterErrors}
            onApply={handleApplyFilters}
            onChange={handleFilterChange}
            onClear={() => applyFilters(EMPTY_FILE_FILTERS)}
            uploaderOptions={uploaderOptions}
            values={draftFilters}
          />
        ) : null}
        <AppliedFilterChips
          chips={describeAppliedFilters(appliedFilters, uploaderOptions)}
          onClearAll={() => applyFilters(EMPTY_FILE_FILTERS)}
          onRemove={(key) => applyFilters(removeAppliedFilter(appliedFilters, key))}
        />
        {/* Mostrado a todos, como nos frames: sem `files.files.create`, o
            servidor recusa e o envio mostra o pop-up "Sem permissão para
            enviar" (pendência da especificação de UX/UI, seção 5). */}
        <Button
          iconLeft="plus"
          label="Enviar arquivo"
          onPress={() => router.push("/files/upload")}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.uploadButton}
        />
        {renderResult()}
      </KeyboardAwareScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  uploadButton: { borderRadius: 12 },
  loadingContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
    gap: 12,
  },
  loadingText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  listHeader: {
    flexDirection: "row",
    alignItems: "baseline",
    justifyContent: "space-between",
    gap: 12,
  },
  listTitle: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  listCount: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.subtle },
  list: { gap: 16 },
});
