import { StyleSheet, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { Caption, ListCard, SectionLabel } from "@/features/chat/components/ChatParts";
import ColleagueRow from "@/features/chat/components/ColleagueRow";
import { LOAD_FAILURE, loadFailureOf } from "@/features/chat/conversation-presentation";
import { RESTRICTED_CONTACT_TAG } from "@/features/chat/request-model";

// Peças da busca de colegas que abre a conversa: "Nova conversa" (CHAT 22.04 e 22.05) e a
// busca da lista de conversas (AJUSTE-038).

// SPEC-027 (T043; CHAT 27.03): a página tem pessoa de perfil restrito, que
// aparece sem indicador para quem não pode conversar com ela (FR-005a).
export const RESTRICTED_PRESENCE_NOTICE = "Só quem pode conversar com estas pessoas vê se elas estão online.";

/** A busca sem resultado (CHAT 22.05). Sem `onClear`, fica sem o "Limpar busca". */
export function NoMatchState({ title = "Nenhum colega encontrado", onClear }) {
  return (
    <StateCard
      action={onClear ? { label: "Limpar busca", onPress: onClear } : undefined}
      description="Confira o nome digitado ou busque por parte dele."
      icon="search"
      title={title}
      tone={STATE_CARD_TONES.NEUTRAL}
      variant="frame"
    />
  );
}

/**
 * Por que a conversa com o colega tocado não abriu, com "Tentar novamente" quando foi a
 * conexão.
 *
 * @param {object} opening o que `useOpenColleague` devolve.
 */
export function OpenFailureNotice({ opening, onRetry }) {
  if (!opening.notice) return null;

  return (
    <View style={styles.notice}>
      <InlineAlert
        description={opening.notice.description}
        title={opening.notice.title}
        tone={opening.isOfflineBlocked ? ALERT_TONES.WARNING : ALERT_TONES.DANGER}
      />
      {opening.isOfflineBlocked ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Tentar novamente"
          onPress={onRetry}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.centered}
        />
      ) : null}
    </View>
  );
}

/**
 * Os colegas, com o rótulo, "Carregar mais colegas" e a legenda (CHAT 22.04). O toque abre
 * a conversa.
 *
 * @param {object[]} colleagues os `ChatProfile` mostrados.
 * @param {object} directory o que `useDirectorySearch` devolve, para as páginas seguintes.
 * @param {string} label "SUGESTÕES", "COLEGAS · 3".
 * @param {object} opening o que `useOpenColleague` devolve.
 * @param {(userId: string) => string | null} presenceOf o que `usePresence` devolve.
 */
export default function ColleagueList({ colleagues, directory, label, opening, presenceOf }) {
  const loadMoreFailure = loadFailureOf(directory.loadMoreError);
  const hasRestricted = colleagues.some((profile) => profile.contactRestricted);

  return (
    <>
      <SectionLabel>{label}</SectionLabel>
      {colleagues.length > 0 ? (
        <ListCard accessibilityLabel="Colegas encontrados">
          {colleagues.map((profile, index) => (
            <ColleagueRow
              busy={opening.openingId === profile.id}
              disabled={Boolean(opening.openingId) || opening.isOfflineBlocked}
              isLast={index === colleagues.length - 1}
              key={profile.id}
              onPress={opening.openWith}
              presence={presenceOf(profile.id)}
              profile={profile}
              tag={profile.contactRestricted ? RESTRICTED_CONTACT_TAG : undefined}
            />
          ))}
        </ListCard>
      ) : null}
      {hasRestricted ? <InlineAlert description={RESTRICTED_PRESENCE_NOTICE} /> : null}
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
      {directory.hasMore ? (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={loadMoreFailure ? "Tentar novamente" : "Carregar mais colegas"}
          loading={directory.isLoadingMore}
          loadingLabel="Carregando…"
          onPress={directory.loadMore}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.centered}
        />
      ) : null}
      <Caption>O Chat mostra só nome, foto, cargo e propriedade dos colegas.</Caption>
    </>
  );
}

const styles = StyleSheet.create({
  notice: { gap: 12 },
  centered: { alignSelf: "center", borderRadius: 10 },
});
