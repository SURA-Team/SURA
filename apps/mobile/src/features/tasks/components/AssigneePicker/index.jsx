import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SearchField from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  Caption,
  ListCard,
  SelectionMark,
} from "@/features/chat/components/ChatParts";
import ColleagueRow, { COLLEAGUE_SELECTION } from "@/features/chat/components/ColleagueRow";
import useAssigneeOptions from "@/features/tasks/useAssigneeOptions";
import { ASSIGNEE_SEARCH_MAX_LENGTH } from "@/services/tasks/tasks-service";
import { colors, fontVariants } from "@/theme";

// Textos dos frames TAR 35.10 a 35.14. Os marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência da T096).
export const ASSIGNEE_PICKER_TEXTS = Object.freeze({
  title: "Escolher responsável",
  // O frame traz o nome da propriedade ("Colegas ativos do Hotel Batel."), que
  // `listAssigneeOptions` não devolve. PENDENTE (UX/UI): o texto sem o nome.
  subtitle: "Colegas ativos da sua propriedade. Toque para escolher.",
  search: "Buscar colega pelo nome",
  self: "Eu (lembrete)",
  selfDetail: "Só você vê · vira um lembrete",
  colleagues: "COLEGAS",
  results: "RESULTADOS",
  footer: "Aparecem só colegas ativos da sua propriedade.",
  loading: "Carregando colegas…",
  emptyTitle: "Nenhum colega ativo na propriedade",
  emptyDescription: "Você ainda pode criar um lembrete só seu.",
  emptyAction: "Criar lembrete",
  errorTitle: "Não foi possível carregar os colegas",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  // PENDENTE (UX/UI): a busca sem resultado não está nos frames.
  noResultTitle: "Nenhum colega encontrado",
  noResultDescription: "Confira o nome digitado ou busque por parte dele.",
  clearSearch: "Limpar busca",
  loadMore: "Carregar mais colegas",
  loadingMore: "Carregando…",
});

/** `AssigneeOption` no formato que `ColleagueRow` mostra: nome, foto e cargo. */
export function profileOfOption(option) {
  return {
    id: option.id,
    name: option.name,
    status: "active",
    photoUrl: option.photoUrl,
    jobTitle: option.jobTitleName ? { name: option.jobTitleName } : undefined,
  };
}

/**
 * Escolha do responsável (SPEC-035, história 2; frames TAR 35.10 a 35.14), em
 * tela cheia, como nos frames, com "Voltar" para o formulário. "Eu (lembrete)"
 * fica no topo, à parte, porque o servidor não devolve quem pede. A busca pelo
 * nome espera o atraso de `useDebouncedValue`.
 *
 * `selectedId` é o colega escolhido, ou `null` para o lembrete; com
 * `hasNoSelection`, como na tarefa devolvida, nada aparece escolhido. `onSelect`
 * recebe a opção (`AssigneeOption`) ou `null` para "Eu (lembrete)". `notice`
 * aparece no topo, como o aviso do colega que não pode mais receber a tarefa.
 */
export default function AssigneePicker({
  selectedId,
  hasNoSelection = false,
  selfName,
  context,
  notice,
  onSelect,
  onBack,
}) {
  const [search, setSearch] = useState("");
  const options = useAssigneeOptions(search, context);
  const texts = ASSIGNEE_PICKER_TEXTS;
  const isSelfSelected = !selectedId && !hasNoSelection;

  function renderColleagues() {
    if (options.isLoading) {
      return (
        <>
          <Text accessibilityRole="header" style={styles.sectionLabel}>
            {texts.colleagues}
          </Text>
          <SkeletonList count={4} label={texts.loading} />
          <Caption style={styles.caption}>{texts.loading}</Caption>
        </>
      );
    }

    if (options.error) {
      return (
        <StateCard
          action={{ label: texts.retry, onPress: options.reload }}
          description={texts.errorDescription}
          icon="alert"
          title={texts.errorTitle}
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (options.items.length === 0) {
      return options.isSearching ? (
        <StateCard
          action={{ label: texts.clearSearch, onPress: () => setSearch("") }}
          description={texts.noResultDescription}
          icon="search"
          title={texts.noResultTitle}
        />
      ) : (
        <StateCard
          action={{ label: texts.emptyAction, onPress: () => onSelect(null) }}
          description={texts.emptyDescription}
          icon="users"
          title={texts.emptyTitle}
        />
      );
    }

    const label = options.isSearching ? texts.results : texts.colleagues;

    return (
      <>
        <Text accessibilityRole="header" style={styles.sectionLabel}>
          {`${label} · ${options.totalItems}`}
        </Text>
        <ListCard accessibilityLabel="Colegas da propriedade" style={styles.colleaguesCard}>
          {options.items.map((option, index) => (
            <ColleagueRow
              accessibilityHint="Escolhe este colega como responsável"
              isLast={index === options.items.length - 1}
              key={option.id}
              onPress={() => onSelect(option)}
              profile={profileOfOption(option)}
              selected={option.id === selectedId}
              selection={COLLEAGUE_SELECTION.SINGLE}
              variant="frame"
            />
          ))}
        </ListCard>
        {options.loadMoreError ? (
          <InlineNotice message="Não foi possível carregar mais colegas." />
        ) : null}
        {options.hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={options.loadMoreError ? texts.retry : texts.loadMore}
            loading={options.isLoadingMore}
            loadingLabel={texts.loadingMore}
            onPress={options.loadMore}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.loadMore}
          />
        ) : null}
        <Caption style={styles.caption}>{texts.footer}</Caption>
      </>
    );
  }

  return (
    <KeyboardAwareScrollView
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
    >
      <PageHeading onBack={onBack} subtitle={texts.subtitle} title={texts.title} variant="frame" />
      {notice ? <InlineNotice message={notice} /> : null}
      <SearchField
        accessibilityLabel={texts.search}
        maxLength={ASSIGNEE_SEARCH_MAX_LENGTH}
        onChangeText={setSearch}
        onClear={() => setSearch("")}
        placeholder={texts.search}
        style={styles.search}
        value={search}
        variant="frame"
      />
      {options.isSearching ? null : (
        <Pressable
          accessibilityHint="Cria um lembrete só seu"
          accessibilityLabel={`${texts.self}, ${texts.selfDetail}`}
          accessibilityRole="radio"
          accessibilityState={{ checked: isSelfSelected }}
          onPress={() => onSelect(null)}
          style={({ pressed }) => [styles.selfCard, pressed && styles.pressed]}
        >
          <Avatar colored name={selfName || "Eu"} size={48} />
          <View style={styles.selfTexts}>
            <Text style={styles.selfName}>{texts.self}</Text>
            <Text style={styles.selfDetail}>{texts.selfDetail}</Text>
          </View>
          <SelectionMark checked={isSelfSelected} single />
        </Pressable>
      )}
      {renderColleagues()}
    </KeyboardAwareScrollView>
  );
}

// Medidas do TAR 35.11.
const styles = StyleSheet.create({
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    // O "Voltar" do frame já tem 13 em cima do texto: 11 + 13 dão os 24.
    paddingTop: 11,
    gap: 16,
  },
  // Fora de uma linha, o campo não cresce: `flex: 0` zeraria a altura na web.
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", borderRadius: 12 },
  selfCard: {
    minHeight: 82,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  pressed: { opacity: 0.72 },
  selfTexts: { flex: 1, minWidth: 0, gap: 2 },
  selfName: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  selfDetail: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  sectionLabel: {
    ...fontVariants.inter.semiBold,
    paddingTop: 4,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  colleaguesCard: { paddingVertical: 4 },
  caption: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
