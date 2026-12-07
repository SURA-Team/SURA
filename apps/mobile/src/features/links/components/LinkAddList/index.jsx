import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import PageHeading from "@/components/ui/PageHeading";
import SearchField from "@/components/ui/SearchField";
import { ChecklistOption } from "@/features/links/components/LinkChecklist";
import { LinkLoadMore } from "@/features/links/components/LinkListControls";
import LinkSection from "@/features/links/components/LinkSection";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import SelectionActions from "@/features/links/components/SelectionActions";
import {
  LINKS_ORIGIN,
  getItemHandoffContext,
  handoffItem,
  offerItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} from "@/features/links/item-handoff";
import { countLabel } from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useLoadMoreList from "@/features/links/use-load-more-list";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { colors, fontVariants } from "@/theme";

// Oito por vez, como o "Mostrando 1–8 de 24 setores" do VINC 15.
export const ADD_LIST_PAGE_SIZE = 8;

/** "1 novo selecionado" e "2 novos selecionados" (VINC 15 e 16). */
export function formatNewSelectionCounter(count) {
  return count === 1 ? "1 novo selecionado" : `${count} novos selecionados`;
}

/** "Adicionar 2 setores", "Adicionar 1 cargo", ou "Adicionar" sem escolha. */
export function addItemsLabel(count, [singular, plural]) {
  return count > 0 ? `Adicionar ${countLabel(count, singular, plural)}` : "Adicionar";
}

/**
 * Lista completa para acrescentar setores ou cargos a uma seleção de Vínculos
 * (VINC 15, 16 e 16.1; DEC-045; D15 da pesquisa da SPEC-008).
 *
 * A seleção abre a passagem `pickedKind` com `{ lockedIds, name }`: os itens
 * de `lockedIds` aparecem marcados, esmaecidos e "· já vinculado". Os itens
 * escolhidos ficam em `picked`, mantidos entre buscas e páginas, e "Adicionar N"
 * os oferece à seleção e volta, sem gravar nada. "+ Cadastrar novo" abre o
 * cadastro com `origin=links` e volta com o item novo escolhido. Sem a
 * passagem aberta, como numa recarga da página na web, volta à seleção.
 *
 * @param {object} props
 * @param {string} props.pickedKind passagem lista completa → seleção.
 * @param {string} props.createdKind passagem cadastro → lista completa.
 * @param {string} props.fallback rota da seleção.
 * @param {(page: number, search: string) => Promise<{ items: object[], pagination: object }>} props.fetchPage
 *   lê uma página de itens ativos; precisa ser estável entre renderizações.
 * @param {string} props.noun "setor" ou "cargo".
 * @param {[string, string]} props.itemLabels singular e plural.
 */
export default function LinkAddList({
  pickedKind,
  createdKind,
  fallback,
  fetchPage,
  title,
  subtitle,
  sectionTitle,
  sectionDescription,
  noun,
  itemLabels,
  entity,
  createPath,
  canCreate,
  canAccess,
  access,
  permissionsLoaded,
  permissionsFailed,
  onReloadPermissions,
}) {
  const [context] = useState(() => getItemHandoffContext(pickedKind));
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim());
  const [picked, setPicked] = useState({});
  const [dialog, setDialog] = useState(null);

  const lockedIds = context?.lockedIds ?? [];
  const pickedItems = Object.values(picked);
  const pickedCount = pickedItems.length;

  // PENDENTE: DEC-046 q2 (item 7 do plano da SPEC-008): sair com itens
  // escolhidos pede "Descartar alterações?", como nas seleções.
  const { leave, requestLeave } = useLeaveGuard({ isDirty: pickedCount > 0, fallback, setDialog });

  // Sem a passagem aberta pela seleção, não há para onde levar os itens.
  useEffect(() => {
    if (!context) router.replace(fallback);
  }, [context, fallback]);

  const fetchListPage = useCallback(
    (page) => fetchPage(page, debouncedSearch),
    [debouncedSearch, fetchPage],
  );
  const list = useLoadMoreList({
    enabled: Boolean(context) && permissionsLoaded && canAccess,
    pageSize: ADD_LIST_PAGE_SIZE,
    queryKey: debouncedSearch,
    fetchPage: fetchListPage,
  });

  // A cada foco relê a lista: ao voltar do cadastro, o item novo aparece nela
  // e já vem escolhido.
  const reloadList = list.reload;
  useFocusEffect(
    useCallback(() => {
      const created = handoffItem(takeItemHandoff(createdKind));
      if (created) setPicked((current) => ({ ...current, [created.id]: created }));

      return reloadList();
    }, [createdKind, reloadList]),
  );

  function toggle(id) {
    // Item que já está na seleção fica travado: não entra na contagem.
    if (lockedIds.includes(id)) return;
    const item = list.items.find((candidate) => candidate.id === id);
    setPicked((current) => {
      if (current[id]) {
        const { [id]: _removed, ...rest } = current;
        return rest;
      }
      return item ? { ...current, [id]: handoffItem(item) } : current;
    });
  }

  function openCreateForm() {
    startItemHandoff(createdKind);
    router.push({ pathname: createPath, params: { origin: LINKS_ORIGIN } });
  }

  function confirm() {
    offerItemHandoff(pickedKind, pickedItems);
    leave();
  }

  const createButton = canCreate ? (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      iconLeft="plus"
      iconSize={14}
      label={`Cadastrar novo ${noun}`}
      onPress={openCreateForm}
      size={BUTTON_SIZES.LARGE}
      style={styles.createButton}
      textStyle={styles.createButtonText}
    />
  ) : null;

  function renderRows() {
    if (list.loadState === "error") {
      return <LinkLoadError entity={entity} onRetry={list.reload} />;
    }
    if (list.loadState === "forbidden") return <LinkNoAccess access={access} />;
    if (list.loadState === "loading") return <LinkLoading count={5} entity={itemLabels[1]} />;

    if (list.items.length === 0) {
      // VINC 16.1 com a busca; sem a busca, nenhum item ativo cadastrado.
      // PENDENTE: DEC-046 q3 (item 7 do plano da SPEC-008) para o texto sem a busca.
      return (
        <>
          <Text style={styles.counter}>Nenhum resultado</Text>
          <Text style={styles.emptyMessage}>
            {debouncedSearch
              ? `Nenhum ${noun} encontrado para "${debouncedSearch}". Confira a escrita ou cadastre um novo ${noun}.`
              : `Nenhum ${noun} cadastrado.`}
          </Text>
        </>
      );
    }

    return (
      <>
        <Text accessibilityLiveRegion="polite" style={styles.counter}>
          {formatNewSelectionCounter(pickedCount)}
        </Text>
        <View accessibilityLabel={sectionTitle} accessibilityRole="list" style={styles.options}>
          {list.items.map((item) => {
            const locked = lockedIds.includes(item.id);
            return (
              <ChecklistOption
                checked={Boolean(picked[item.id])}
                item={item}
                key={item.id}
                label={locked ? `${item.name} · já vinculado` : undefined}
                locked={locked}
                onToggle={toggle}
              />
            );
          })}
        </View>
        {/* PENDENTE: DEC-046 q1 (item 7 do plano da SPEC-008): "Mostrar mais N". */}
        <LinkLoadMore
          entity={entity}
          failed={list.loadMoreFailed}
          hasMore={list.hasMore}
          itemLabels={itemLabels}
          loaded={list.items.length}
          loadingMore={list.loadingMore}
          nextCount={list.nextCount}
          onLoadMore={list.loadMore}
          total={list.totalItems}
        />
      </>
    );
  }

  function renderContent() {
    if (!context) return null;
    if (permissionsFailed) return <LinkLoadError entity={entity} onRetry={onReloadPermissions} />;
    if (!permissionsLoaded) return <LinkLoading count={5} entity={itemLabels[1]} />;
    if (!canAccess) return <LinkNoAccess access={access} />;

    return (
      <LinkSection description={sectionDescription} title={sectionTitle}>
        <SearchField
          accessibilityLabel={`Buscar ${noun}`}
          onChangeText={setSearch}
          placeholder={`Buscar ${noun}`}
          style={styles.search}
          value={search}
        />
        {renderRows()}
        {createButton}
      </LinkSection>
    );
  }

  const showActionBar = Boolean(context) && permissionsLoaded && !permissionsFailed && canAccess;

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={requestLeave}
          subtitle={context ? subtitle(context) : undefined}
          title={title}
        />
        {renderContent()}
      </ScrollView>

      {showActionBar ? (
        <SelectionActions
          changesCount={pickedCount}
          fixed
          onCancel={requestLeave}
          onSave={confirm}
          saveLabel={addItemsLabel(pickedCount, itemLabels)}
        />
      ) : null}

      <AppModal {...(dialog ?? {})} onRequestClose={() => setDialog(null)} visible={Boolean(dialog)} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  // Busca com raio 12 (VINC 15 e 16).
  // O SearchField usa `flex: 1` para dividir a linha com os filtros; aqui ele
  // fica sozinho na coluna. `flex: 0` vira `0 1 0%` no web e zera a altura,
  // por isso as três propriedades vão explícitas.
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", borderRadius: 12 },
  // "2 novos selecionados" e "Nenhum resultado": 12 px, médio, roxo.
  counter: { fontSize: 12, ...fontVariants.inter.medium, color: colors.brand.primary },
  emptyMessage: {
    fontSize: 12,
    lineHeight: 18,
    ...fontVariants.inter.medium,
    textAlign: "center",
    color: colors.brand.primary,
  },
  options: { gap: 10 },
  // Como o "+ Adicionar" das seleções: 48 de altura, raio 12, contorno de 1,5.
  createButton: {
    width: "100%",
    borderRadius: 12,
    borderWidth: 1.5,
    borderColor: colors.palette.primary[500],
  },
  createButtonText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
});
