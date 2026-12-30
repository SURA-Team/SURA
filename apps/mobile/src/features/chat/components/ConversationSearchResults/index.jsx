import { router } from "expo-router";
import { useState } from "react";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import {
  ListCard,
  ListLoadingCaption,
  OptionRow,
  SectionLabel,
  SkeletonRows,
} from "@/features/chat/components/ChatParts";
import ColleagueList, { NoMatchState, OpenFailureNotice } from "@/features/chat/components/ColleagueList";
import ConversationRow from "@/features/chat/components/ConversationRow";
import { formatCount, LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import { canSearch, searchRouteWithText } from "@/features/chat/search-model";
import useConversationSearch from "@/features/chat/useConversationSearch";
import useOpenColleague from "@/features/chat/useOpenColleague";
import usePresence from "@/features/chat/usePresence";

/** "COLEGAS · 3", ou só "COLEGAS" enquanto o total não se conhece. */
function countedLabelOf(label, count, isKnown) {
  return isKnown ? `${label} · ${formatCount(count)}` : label;
}

/**
 * Resultado da busca na lista de conversas (AJUSTE-038), no lugar da lista: as conversas
 * com o nome buscado e, abaixo, os colegas com quem a pessoa ainda não conversou, como no
 * CHAT 22.04. Sem nenhum dos dois, o aviso do CHAT 22.05. Os frames desenham o campo, e
 * não o resultado.
 *
 * A linha "Buscar … nas mensagens" leva o texto à busca no histórico (SPEC-033), em todas
 * as conversas. Vem antes do aviso, para o teclado não a cobrir quando nada é encontrado.
 * Não aparece sem conexão, porque aquela busca também precisa dela (CHAT 33.09), nem com um
 * texto que ela não aceita, como "J.".
 *
 * Existe só durante a busca: ao apagar o texto, a lista volta como estava, e a próxima
 * busca começa do zero.
 *
 * @param {object[]} items a lista na tela, com `hasMore` e `isOffline`
 *   (`useConversationPages`).
 * @param {string} term texto da busca, com 2 caracteres ou mais.
 */
export default function ConversationSearchResults({
  context,
  hasMore,
  isOffline,
  items,
  onClear,
  onOpenConversation,
  term,
}) {
  const search = useConversationSearch(term, context, { items, hasMore, isOffline });
  const { colleagues, conversations, directory, failure, isLoading } = search;
  const opening = useOpenColleague(context, {
    onOpen: (conversation) => router.push(`/chat/${encodeURIComponent(conversation.id)}`),
    onUnavailable: directory.reload,
  });
  const presenceOf = usePresence([
    ...conversations.map((conversation) => conversation.counterpart?.id),
    ...colleagues.map((profile) => profile.id),
  ]);

  // Ajuste durante a renderização: o aviso de que a conversa não abriu vale só para a busca
  // em que apareceu.
  const [noticeTerm, setNoticeTerm] = useState(term);
  if (noticeTerm !== term) {
    setNoticeTerm(term);
    opening.clearFailure();
  }

  const showsColleagues = colleagues.length > 0 || search.hasMoreColleagues;
  const isEmpty = !isLoading && !failure && conversations.length === 0 && !showsColleagues;
  const isConnectionLost =
    isOffline ||
    opening.isOfflineBlocked ||
    [failure, loadFailureOf(directory.loadMoreError)].includes(LOAD_FAILURE.OFFLINE);
  const offersMessages = !isLoading && !isConnectionLost && canSearch(term);

  function retryOpening() {
    opening.clearFailure();
    directory.reload();
  }

  return (
    <>
      <OpenFailureNotice onRetry={retryOpening} opening={opening} />
      {conversations.length > 0 ? (
        <>
          <SectionLabel>
            {countedLabelOf("CONVERSAS", conversations.length, search.hasAllConversations)}
          </SectionLabel>
          <ListCard accessibilityLabel="Conversas encontradas">
            {conversations.map((conversation, index) => (
              <ConversationRow
                conversation={conversation}
                isLast={index === conversations.length - 1}
                key={conversation.id}
                onPress={onOpenConversation}
                presence={presenceOf(conversation.counterpart?.id)}
                viewerId={context.userId}
              />
            ))}
          </ListCard>
        </>
      ) : null}
      {isLoading ? (
        <>
          <ListCard accessibilityLabel="Resultado da busca">
            <SkeletonRows count={3} />
          </ListCard>
          <ListLoadingCaption label="Buscando…" />
        </>
      ) : null}
      {failure ? (
        <InlineAlert
          action={{ label: "Tentar novamente", onPress: search.reload }}
          description={
            failure === LOAD_FAILURE.OFFLINE
              ? "Verifique sua internet e tente novamente."
              : "Tente novamente em alguns instantes."
          }
          title={failure === LOAD_FAILURE.OFFLINE ? "Sem conexão" : "Não foi possível completar a busca"}
          tone={ALERT_TONES.DANGER}
        />
      ) : null}
      {showsColleagues ? (
        <ColleagueList
          colleagues={colleagues}
          directory={directory}
          label={countedLabelOf("COLEGAS", colleagues.length, !search.hasMoreColleagues)}
          opening={opening}
          presenceOf={presenceOf}
        />
      ) : null}
      {offersMessages ? (
        <ListCard accessibilityLabel="Buscar nas mensagens">
          <OptionRow
            description="Em todas as suas conversas"
            icon="search"
            onPress={() => router.push(searchRouteWithText(term))}
            title={`Buscar “${term}” nas mensagens`}
          />
        </ListCard>
      ) : null}
      {isEmpty ? (
        // Sem conexão, os colegas não foram buscados.
        <NoMatchState
          onClear={onClear}
          title={isOffline ? "Nenhuma conversa encontrada" : "Nenhuma conversa ou colega encontrado"}
        />
      ) : null}
    </>
  );
}
