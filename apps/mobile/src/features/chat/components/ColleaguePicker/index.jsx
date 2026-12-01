import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Chip from "@/components/ui/Chip";
import EmptyState from "@/components/ui/EmptyState";
import FieldError from "@/components/ui/FieldError";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SearchField from "@/components/ui/SearchField";
import SkeletonList from "@/components/ui/SkeletonList";
import { ChatLoadFailure } from "@/features/chat/components/ChatLoadStates";
import ColleagueRow from "@/features/chat/components/ColleagueRow";
import {
  counterpartNameOf,
  LOAD_FAILURE,
  loadFailureOf,
} from "@/features/chat/conversation-presentation";
import {
  CHAT_SEARCH_MAX_LENGTH,
  CHAT_SEARCH_MIN_LENGTH,
} from "@/features/chat/new-conversation-model";
import { colors, fontVariants, typography } from "@/theme";

const OFFLINE_SEARCH_DESCRIPTION =
  "Verifique sua internet. A busca de colegas volta assim que a conexão voltar.";

/**
 * Participantes escolhidos e busca de colegas ativos, de `useColleaguePicker`:
 * "Criar grupo ou canal" (CHAT 22.07) e "Adicionar participantes" (CHAT
 * 22.23). Os escolhidos aparecem como etiquetas com o "x" para retirar; tocar
 * num colega do resultado o marca ou desmarca.
 *
 * @param {ReturnType<import("@/features/chat/useColleaguePicker").default>} picker
 * @param {string} [error] erro do campo, como "Escolha ao menos um participante."
 * @param {boolean} [disabled] bloqueia a escolha enquanto a ação corre.
 */
export default function ColleaguePicker({ picker, label = "Participantes", error, disabled = false }) {
  const { results, selected, selectedIds } = picker;
  const count = selected.length;

  function renderResults() {
    if (results.isIdle) {
      return (
        <Text style={styles.hint}>
          {`Digite ao menos ${CHAT_SEARCH_MIN_LENGTH} letras do nome do colega.`}
        </Text>
      );
    }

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
        <EmptyState
          description="Confira o nome digitado. A busca mostra só colegas ativos."
          iconName="search"
          title="Nenhum colega encontrado"
        />
      );
    }

    const loadMoreFailure = loadFailureOf(results.loadMoreError);

    return (
      <>
        <View accessibilityLabel="Colegas encontrados" style={styles.list}>
          {results.items.map((profile) => (
            <ColleagueRow
              disabled={disabled}
              key={profile.id}
              onPress={picker.toggle}
              profile={profile}
              selected={selectedIds.includes(profile.id)}
            />
          ))}
        </View>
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
    <View style={styles.container}>
      <View style={styles.heading}>
        <Text style={styles.label}>{label.toUpperCase()}</Text>
        <Text style={styles.count}>
          {count === 1 ? "1 escolhido" : `${count} escolhidos`}
        </Text>
      </View>
      {count > 0 ? (
        <View accessibilityLabel="Participantes escolhidos" style={styles.chips}>
          {selected.map((profile) => {
            const name = counterpartNameOf(profile);

            return (
              <Chip
                key={profile.id}
                label={name}
                onRemove={disabled ? undefined : () => picker.remove(profile.id)}
                removeLabel={`Retirar ${name}`}
              />
            );
          })}
        </View>
      ) : null}
      <FieldError message={error} />
      <SearchField
        accessibilityLabel="Buscar colega pelo nome"
        maxLength={CHAT_SEARCH_MAX_LENGTH}
        onChangeText={picker.setSearch}
        placeholder="Buscar colega pelo nome"
        style={styles.search}
        value={picker.search}
      />
      {renderResults()}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  heading: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  label: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  count: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  search: { flex: 0 },
  hint: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  list: {
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
  },
  loadMore: { alignSelf: "center", borderRadius: 10 },
});
