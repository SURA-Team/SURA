import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import LinkedCollaboratorsStates, {
  TRANSFER_LIST,
  TransferListSkeleton,
} from "@/features/properties/components/LinkedCollaboratorsStates";
import {
  SectorInfoNote,
  SectorSavedNotice,
} from "@/features/properties/components/PropertySectorParts";
import {
  TransferActionBar,
  TransferListFooter,
  TransferMark,
  TransferSearchField,
} from "@/features/properties/components/TransferParts";
import {
  isCollaboratorSelected,
  toSelectedCollaborator,
} from "@/features/properties/collaborator-transfer-model";
import {
  OFFLINE_MESSAGE,
  collaboratorName,
  collaboratorRole,
  listSubtitle,
  selectionSummary,
  shownSummary,
  transferLabel,
} from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import { LIST_PHASE } from "@/features/properties/use-paged-search";

const SUBJECT = TRANSFER_LIST.COLLABORATORS;
const NOUNS = ["colaborador", "colaboradores"];
const LIST_PHASES = [LIST_PHASE.READY, LIST_PHASE.SEARCHING];
// Estados em que quem já está marcado pode seguir (PROP 18.01, 18.03 e 18.06).
const TRANSFER_PHASES = [...LIST_PHASES, LIST_PHASE.NO_RESULTS];

function CollaboratorRow({ person, checked, divided, onPress }) {
  const item = toSelectedCollaborator(person);
  const name = collaboratorName(item);
  const role = collaboratorRole(item);

  return (
    <Pressable
      accessibilityLabel={[name, role].filter(Boolean).join(", ")}
      accessibilityRole="checkbox"
      accessibilityState={{ checked }}
      onPress={onPress}
      style={({ pressed }) => [
        divided && transferStepStyles.divided,
        pressed && transferStepStyles.pressed,
      ]}
    >
      <PersonRow badge={<TransferMark checked={checked} />} name={name} subtitle={role} />
    </Pressable>
  );
}

/**
 * Convites pendentes: só a quantidade e o aviso, sem listar cada um (D5; DEC-075,
 * q2). Ficam fora da lista, da seleção e do "M".
 */
function PendingInvitations({ count }) {
  return (
    <View style={transferStepStyles.card}>
      <Text accessibilityRole="header" style={transferStepStyles.cardTitle}>
        {`Convites pendentes (${count})`}
      </Text>
      <SectorInfoNote message="Convites não são transferidos. Serão cancelados ao inativar a propriedade." />
    </View>
  );
}

/**
 * Primeira etapa: os colaboradores vinculados à propriedade, com a busca, a
 * seleção, "N de M selecionados" e os convites pendentes (SPEC-018; PROP 18.01 a
 * 18.10 e 18.24). A seleção não muda com a busca nem com a página.
 *
 * @param {object} list resultado de `usePagedSearch`.
 * @param {string} [notice] aviso flutuante de quem acabou de ser transferido.
 */
export default function LinkedCollaboratorsStep({
  propertyName,
  list,
  selected,
  notice,
  onHideNotice,
  onToggle,
  onBack,
  onTransfer,
}) {
  const showsList = LIST_PHASES.includes(list.phase);
  const showsSearch = showsList || list.phase === LIST_PHASE.NO_RESULTS;
  const canTransfer =
    selected.length > 0 && TRANSFER_PHASES.includes(list.phase) && !list.isOffline;

  return (
    <View style={transferStepStyles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={transferStepStyles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={onBack}
          subtitle={listSubtitle(propertyName, list.total)}
          title="Colaboradores vinculados"
          variant="frame"
        />

        {list.isOffline ? (
          <OfflineBanner
            action={{ label: "Tentar novamente", onPress: list.retryOffline }}
            message={OFFLINE_MESSAGE}
          />
        ) : null}

        {showsSearch ? (
          // Sem resultados, a busca fica fora do cartão (PROP 18.06). O campo é o
          // mesmo nos dois casos: trocá-lo de lugar fecharia o teclado.
          <View style={showsList ? transferStepStyles.card : transferStepStyles.plain}>
            {showsList ? (
              <View style={transferStepStyles.intro}>
                <Text accessibilityRole="header" style={transferStepStyles.cardTitle}>
                  Colaboradores
                </Text>
                <Text style={transferStepStyles.hint}>
                  Marque quem será transferido. A propriedade só pode ser inativada quando não restar
                  ninguém.
                </Text>
              </View>
            ) : null}
            <TransferSearchField key="search" list={list} placeholder="Buscar colaborador" />
            {showsList ? (
              <Text accessibilityLiveRegion="polite" style={transferStepStyles.selection}>
                {selectionSummary(selected.length, list.total ?? list.totalItems)}
              </Text>
            ) : null}
            {list.phase === LIST_PHASE.READY ? (
              <>
                <View accessibilityRole="list" style={transferStepStyles.list}>
                  {list.items.map((person, index) => (
                    <CollaboratorRow
                      checked={isCollaboratorSelected(selected, person.id)}
                      divided={index > 0}
                      key={person.id}
                      onPress={() => onToggle(person)}
                      person={person}
                    />
                  ))}
                </View>
                <TransferListFooter
                  failureMessage="Não foi possível carregar mais colaboradores. Tente novamente."
                  list={list}
                  summary={shownSummary(list.items.length, list.totalItems, Boolean(list.listSearch), NOUNS)}
                />
              </>
            ) : null}
            {list.phase === LIST_PHASE.SEARCHING ? <TransferListSkeleton subject={SUBJECT} /> : null}
            {list.phase === LIST_PHASE.NO_RESULTS ? (
              <LinkedCollaboratorsStates
                onClearSearch={list.clearSearch}
                search={list.listSearch}
                state={list.phase}
                subject={SUBJECT}
              />
            ) : null}
          </View>
        ) : list.phase === LIST_PHASE.OFFLINE ? null : (
          <LinkedCollaboratorsStates onRetry={list.reload} state={list.phase} subject={SUBJECT} />
        )}

        {/* Na busca, o bloco sai (PROP 18.03); a contagem volta ao limpar a busca. */}
        {showsList && !list.listSearch && list.pendingInvitationsCount > 0 ? (
          <PendingInvitations count={list.pendingInvitationsCount} />
        ) : null}
      </KeyboardAwareScrollView>

      {/* Sem altura: o aviso flutua logo acima da barra fixa (PROP 18.24). */}
      <View>
        <SectorSavedNotice message={notice} onHide={onHideNotice} style={styles.notice} />
      </View>

      <TransferActionBar
        backLabel="Voltar"
        disabled={!canTransfer}
        label={transferLabel(selected.length)}
        onBack={onBack}
        onPress={onTransfer}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  notice: { bottom: 16 },
});
