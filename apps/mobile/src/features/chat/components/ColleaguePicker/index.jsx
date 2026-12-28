import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard from "@/components/ui/StateCard";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import { Caption, ListCard, SelectedChip } from "@/features/chat/components/ChatParts";
import ColleagueRow from "@/features/chat/components/ColleagueRow";
import {
  counterpartNameOf,
  LOAD_FAILURE,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import { CHAT_SEARCH_MAX_LENGTH } from "@/features/chat/new-conversation-model";
import { colors, fontVariants } from "@/theme";

const OFFLINE_SEARCH_DESCRIPTION =
  "Verifique sua internet. A busca de colegas volta assim que a conexão voltar.";

/** "PARTICIPANTES · 3 SELECIONADOS", "· 1 SELECIONADO", "· NENHUM SELECIONADO". */
export function selectionLabelOf(label, count) {
  const amount =
    count === 0 ? "NENHUM SELECIONADO" : count === 1 ? "1 SELECIONADO" : `${count} SELECIONADOS`;

  return `${label.toUpperCase()} · ${amount}`;
}

/**
 * Os escolhidos, dentro do cartão do formulário (CHAT 22.07, 22.08 e 22.23): o
 * rótulo com a contagem e as pílulas com o "x" para retirar, ou o erro do campo.
 */
export function SelectedColleagues({ picker, label = "Participantes", error, disabled = false }) {
  const { selected } = picker;

  return (
    <View style={styles.selected}>
      <Text style={styles.label}>{selectionLabelOf(label, selected.length)}</Text>
      {selected.length > 0 ? (
        <View accessibilityLabel="Participantes escolhidos" style={styles.chips}>
          {selected.map((profile) => (
            <SelectedChip
              key={profile.id}
              label={counterpartNameOf(profile)}
              onRemove={disabled ? undefined : () => picker.remove(profile.id)}
            />
          ))}
        </View>
      ) : null}
      <FieldError message={error} tone={FIELD_ERROR_TONES.FRAME} />
    </View>
  );
}

/**
 * Busca de colegas ativos e o resultado, de `useColleaguePicker` (CHAT 22.07 e
 * 22.23). Antes de digitar, a lista traz os colegas ativos (contrato, sem
 * `search`). Tocar num colega o marca ou desmarca. `lockedIds` são os que já
 * participam: aparecem apagados, com `lockedNote` ("Já participa do grupo").
 */
export function ColleagueResults({ picker, disabled = false, lockedIds, lockedNote, caption }) {
  const { results, selectedIds } = picker;
  const locked = new Set((lockedIds ?? []).map(String));

  function renderResults() {
    if (results.isLoading) return <SkeletonList count={3} label="Buscando colegas…" />;

    if (results.error) {
      return (
        <ChatLoadFailure
          errorTitle="Não foi possível buscar os colegas"
          failure={loadFailureOf(results.error)}
          offlineDescription={OFFLINE_SEARCH_DESCRIPTION}
          onRetry={results.reload}
        />
      );
    }

    if (results.items.length === 0) {
      return (
        <StateCard
          action={results.isSuggestion ? undefined : { label: "Limpar busca", onPress: () => picker.setSearch("") }}
          description="Confira o nome digitado ou busque por parte dele."
          icon="search"
          title="Nenhum colega encontrado"
        />
      );
    }

    const loadMoreFailure = loadFailureOf(results.loadMoreError);

    return (
      <>
        <ListCard accessibilityLabel="Colegas encontrados">
          {results.items.map((profile, index) => {
            const isLocked = locked.has(String(profile.id));

            return (
              <ColleagueRow
                disabled={disabled}
                isLast={index === results.items.length - 1}
                key={profile.id}
                note={isLocked ? lockedNote : undefined}
                onPress={picker.toggle}
                profile={profile}
                selected={!isLocked && selectedIds.includes(profile.id)}
              />
            );
          })}
        </ListCard>
        {loadMoreFailure ? (
          <InlineAlert
            description={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Verifique sua internet e tente novamente."
                : "Tente novamente em alguns instantes."
            }
            title={
              loadMoreFailure === LOAD_FAILURE.OFFLINE
                ? "Sem conexão"
                : "Não foi possível carregar mais colegas"
            }
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {caption ? <Caption>{caption}</Caption> : null}
        {results.hasMore ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label={loadMoreFailure ? "Tentar novamente" : "Carregar mais colegas"}
            loading={results.isLoadingMore}
            loadingLabel="Carregando…"
            onPress={results.loadMore}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.loadMore}
          />
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.results}>
      <SearchField
        accessibilityLabel="Buscar colega pelo nome"
        appearance={SEARCH_FIELD_APPEARANCES.FRAME}
        highlightOnFocus
        maxLength={CHAT_SEARCH_MAX_LENGTH}
        onChangeText={picker.setSearch}
        onClear={() => picker.setSearch("")}
        placeholder="Buscar colega"
        style={styles.search}
        value={picker.search}
      />
      {renderResults()}
    </View>
  );
}

const styles = StyleSheet.create({
  selected: { gap: 16 },
  label: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.text.secondary,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  results: { gap: 16 },
  // Fora de uma linha, o campo não cresce: `flex: 0` zeraria a altura na web.
  search: { flexGrow: 0, flexShrink: 0, flexBasis: "auto" },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
