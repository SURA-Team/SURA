import { useCallback } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import LinkedCollaboratorsStates, {
  TRANSFER_LIST,
  TransferListSkeleton,
} from "@/features/properties/components/LinkedCollaboratorsStates";
import {
  TransferActionBar,
  TransferListFooter,
  TransferMark,
  TransferSearchField,
} from "@/features/properties/components/TransferParts";
import {
  OFFLINE_MESSAGE,
  describeCollaborators,
  shownSummary,
  transferLabel,
} from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import usePagedSearch, { LIST_PHASE } from "@/features/properties/use-paged-search";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listProperties } from "@/services/properties/properties-service";
import { colors, fontVariants } from "@/theme";

const SUBJECT = TRANSFER_LIST.PROPERTIES;
const NOUNS = ["propriedade", "propriedades"];
const LIST_PHASES = [LIST_PHASE.READY, LIST_PHASE.SEARCHING];
const TRANSFER_PHASES = [...LIST_PHASES, LIST_PHASE.NO_RESULTS];

function PropertyRow({ property, isCurrent, checked, divided, onPress }) {
  const label = isCurrent ? `${property.name} · atual` : property.name;

  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="radio"
      accessibilityState={{ checked, disabled: isCurrent }}
      disabled={isCurrent}
      onPress={onPress}
      style={({ pressed }) => [
        divided && transferStepStyles.divided,
        pressed && transferStepStyles.pressed,
      ]}
    >
      <View style={[styles.row, isCurrent && styles.current]}>
        <View style={styles.thumbnail}>
          <Icon color={colors.brand.primary} name="building" size={20} />
        </View>
        <Text numberOfLines={1} style={styles.name}>
          {label}
        </Text>
        <TransferMark checked={checked} single />
      </View>
    </Pressable>
  );
}

/**
 * Segunda etapa: a propriedade que recebe os colaboradores, uma só, com a busca
 * e a atual desabilitada (SPEC-018; PROP 18.11 a 18.17, 18.25 e 18.26).
 *
 * As opções vêm de `listProperties`, que já traz só as ativas. Com a permissão de
 * transferir só com escopo, origem e destino teriam de ser a propriedade de quem
 * transfere: não há outra possível, e a lista nem é consultada (pesquisa D6).
 */
export default function TransferDestinationStep({
  originPropertyId,
  selected,
  destination,
  onChoose,
  onBack,
  onTransfer,
}) {
  const { grants, isLoaded, hasError, reload: reloadPermissions } = useUserPermissionsState();
  const transferGrants = grants.filter(({ code }) => code === PERMISSIONS.USERS_TRANSFER);
  const hasOnlyScoped = transferGrants.length > 0 && transferGrants.every(({ scope }) => scope);
  // Sem as permissões, não dá para saber se há destino: a falha pede nova tentativa.
  const permissionsFailed = isLoaded && hasError && transferGrants.length === 0;
  // A permissão pode ter saído depois de a lista abrir (cenário 2.4).
  const isForbidden = isLoaded && !hasError && transferGrants.length === 0;
  const list = usePagedSearch(
    useCallback((params) => listProperties(params), []),
    { enabled: isLoaded && !hasOnlyScoped && !permissionsFailed && !isForbidden },
  );
  const hasNoOther =
    list.phase === LIST_PHASE.READY &&
    !list.listSearch &&
    !list.hasMore &&
    list.items.every(({ id }) => id === originPropertyId);

  let phase = list.phase;
  if (permissionsFailed) phase = "error";
  else if (isForbidden) phase = "forbidden";
  else if (hasOnlyScoped || hasNoOther) phase = LIST_PHASE.EMPTY;

  const showsList = LIST_PHASES.includes(phase);
  const showsSearch = showsList || phase === LIST_PHASE.NO_RESULTS;
  const canTransfer = Boolean(destination) && TRANSFER_PHASES.includes(phase) && !list.isOffline;

  return (
    <View style={transferStepStyles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={transferStepStyles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={onBack}
          subtitle={`Escolha a propriedade que vai receber ${describeCollaborators(selected)}.`}
          title="Transferir colaboradores"
          variant="frame"
        />

        {list.isOffline ? (
          <OfflineBanner
            action={{ label: "Tentar novamente", onPress: list.retryOffline }}
            message={OFFLINE_MESSAGE}
          />
        ) : null}

        {showsSearch ? (
          // Sem resultados, a busca fica fora do cartão (PROP 18.14), no mesmo
          // campo: trocá-lo de lugar fecharia o teclado.
          <View style={showsList ? transferStepStyles.card : transferStepStyles.plain}>
            {showsList ? (
              <View style={transferStepStyles.intro}>
                <Text accessibilityRole="header" style={transferStepStyles.cardTitle}>
                  Propriedade de destino
                </Text>
                <Text style={transferStepStyles.hint}>
                  Escolha uma propriedade. Todos vão para ela com o mesmo cargo e setor.
                </Text>
              </View>
            ) : null}
            <TransferSearchField key="search" list={list} placeholder="Buscar propriedade" />
            {showsList && destination ? (
              <View style={styles.chosen}>
                <Text numberOfLines={1} style={styles.chosenText}>
                  {`Destino: ${destination.name}`}
                </Text>
              </View>
            ) : null}
            {phase === LIST_PHASE.READY ? (
              <>
                <View
                  accessibilityLabel="Propriedade de destino"
                  accessibilityRole="radiogroup"
                  style={transferStepStyles.list}
                >
                  {list.items.map((property, index) => (
                    <PropertyRow
                      checked={destination?.id === property.id}
                      divided={index > 0}
                      isCurrent={property.id === originPropertyId}
                      key={property.id}
                      onPress={() => onChoose(property)}
                      property={property}
                    />
                  ))}
                </View>
                <TransferListFooter
                  failureMessage="Não foi possível carregar mais propriedades. Tente novamente."
                  list={list}
                  summary={shownSummary(list.items.length, list.totalItems, Boolean(list.listSearch), NOUNS)}
                />
              </>
            ) : null}
            {phase === LIST_PHASE.SEARCHING ? <TransferListSkeleton subject={SUBJECT} /> : null}
            {phase === LIST_PHASE.NO_RESULTS ? (
              <LinkedCollaboratorsStates
                onClearSearch={list.clearSearch}
                search={list.listSearch}
                state={phase}
                subject={SUBJECT}
              />
            ) : null}
          </View>
        ) : phase === LIST_PHASE.OFFLINE ? null : (
          <LinkedCollaboratorsStates
            onRetry={permissionsFailed ? reloadPermissions : list.reload}
            state={phase}
            subject={SUBJECT}
          />
        )}
      </KeyboardAwareScrollView>

      <TransferActionBar
        backLabel="Cancelar"
        disabled={!canTransfer}
        label={transferLabel(selected.length)}
        onBack={onBack}
        onPress={onTransfer}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  row: { minHeight: 64, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  current: { opacity: 0.5 },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  name: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    minWidth: 0,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  chosen: {
    maxWidth: "100%",
    alignSelf: "flex-start",
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  chosenText: {
    ...fontVariants.inter.semiBold,
    fontSize: 11,
    lineHeight: 16,
    color: colors.brand.primary,
  },
});
