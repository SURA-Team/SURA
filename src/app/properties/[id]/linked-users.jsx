import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareFlatList from "@/components/layout/KeyboardAwareFlatList";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchField from "@/components/ui/SearchField";
import LinkedUserRow from "@/features/properties/components/LinkedUserRow";
import { SWIPE_ACTION } from "@/features/properties/linked-user-swipe";
import InactivatePropertyModal from "@/features/properties/components/InactivatePropertyModal";
import MoveUsersModal from "@/features/properties/components/MoveUsersModal";
import {
  LINKED_USERS_ORIGIN,
  buildMoveTargetOptions,
  describeLinkedUsers,
  filterLinkedUsers,
  getUnlinkUsersErrorMessage,
} from "@/features/properties/property-inactivation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  getPropertyById,
  inactivateLinkedUsers,
  inactivateProperty,
  listProperties,
  listPropertyLinkedUsers,
  moveLinkedUsers,
} from "@/services/properties/properties-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// Controle dos colaboradores vinculados a uma propriedade: listar, selecionar e
// mover ou inativar. Abre pelo botão "Colaboradores vinculados" dos detalhes e pelo
// fluxo de inativação, que precisa da propriedade sem ninguém vinculado.
//
// ESBOÇO. Ainda não há desenho desta tela; a estrutura existe para ser refinada.

// Os mesmos valores das ações do arrasto: arrastar abre o modal da ação direto.
const DIALOG = Object.freeze({
  MOVE: SWIPE_ACTION.MOVE,
  INACTIVATE: SWIPE_ACTION.INACTIVATE,
});

// Sobre quem o modal age: a seleção da barra de ações ou o colaborador que foi
// arrastado. Arrastar não mexe na seleção.
const DIALOG_SOURCE = Object.freeze({ SELECTION: "selection", SWIPE: "swipe" });

// O que aparece quando a última ação deixa a propriedade sem ninguém. Pela
// inativação, segue direto para a confirmação dela; pelo botão dos detalhes, só
// pergunta se quer voltar.
const ALL_UNLINKED_DIALOG = Object.freeze({
  PROMPT: "prompt",
  CONFIRM_INACTIVATION: "confirm-inactivation",
  INACTIVATED: "inactivated",
});

// Grande o bastante para trazer todas as propriedades como destino. Quando
// houver endpoint, trocar por uma busca paginada como a de responsáveis.
const MOVE_TARGETS_PAGE_SIZE = 1000;

// Quantos usuários aparecem de início, e quantos cada "Ver mais" acrescenta.
const USERS_PAGE_SIZE = 10;

// Respiro abaixo dos botões da barra de ações do rodapé.
const ACTION_BAR_BOTTOM_MARGIN = 20;

// Espaço entre a linha de selecionados e os botões da barra de ações.
const ACTION_BAR_ROW_GAP = 20;

// Altura aproximada da barra de ações do rodapé, reservada no fim da lista.
// A base de 130 é a barra sem o espaço entre linhas nem a margem de baixo.
const ACTION_BAR_SPACE = 130 + ACTION_BAR_ROW_GAP + ACTION_BAR_BOTTOM_MARGIN;

function ListSeparator() {
  return <View style={styles.separator} />;
}

function pluralizeSelected(count) {
  return count === 1 ? "1 colaborador" : `${count} colaboradores`;
}

/**
 * Quantos usuários estão na tela, acima e abaixo da lista. A seleção não entra
 * aqui: a contagem dela fica só na barra de ações, que aparece ao selecionar.
 */
function ListStatus({ displayedCount, matchingCount }) {
  return (
    <Text style={styles.listStatusText}>
      Exibindo {displayedCount} de {matchingCount}
    </Text>
  );
}

/**
 * Propriedade e usuários vinculados, lidos juntos. Sem propriedade não há o que
 * listar: a tela mostra "não encontrada" em vez de tratar o 404 dos usuários
 * como falha de carregamento.
 */
async function fetchLinkedUsersData(propertyId, roles) {
  const property = await getPropertyById(propertyId);
  // Os papéis decidem se CPF e e-mail vêm na resposta.
  const users = property
    ? await listPropertyLinkedUsers(propertyId, { roles })
    : [];

  return { property, users };
}

export default function PropertyLinkedUsersScreen() {
  const { id, origin } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const cameFromInactivation =
    (Array.isArray(origin) ? origin[0] : origin) ===
    LINKED_USERS_ORIGIN.INACTIVATION;
  const { user } = useAuth();
  const roles = user?.roles;
  const insets = useSafeAreaInsets();
  // `null` enquanto carrega, como na edição: evita piscar "sem permissão".
  const [permissions, setPermissions] = useState(null);
  const [property, setProperty] = useState(null);
  const [users, setUsers] = useState([]);
  const [loadError, setLoadError] = useState(false);
  const [query, setQuery] = useState("");
  const [displayLimit, setDisplayLimit] = useState(USERS_PAGE_SIZE);
  const [selectedIds, setSelectedIds] = useState(() => new Set());
  // `{ type, userIds, source, isOpen }`. Fechar só baixa `isOpen`: o conteúdo
  // continua ali durante a animação de saída, em vez de virar "0 colaboradores".
  const [dialog, setDialog] = useState(null);
  const hasRequestedMoveTargetsRef = useRef(false);
  // Quem faz a demonstração do arrasto: o primeiro colaborador, uma vez só por
  // abertura da tela. Nem ao voltar da busca, nem quando a lista remonta a
  // linha ao rolar.
  const [swipeHintUserId, setSwipeHintUserId] = useState(null);
  const hasScheduledSwipeHintRef = useRef(false);
  const [moveTargets, setMoveTargets] = useState(null);
  const [feedback, setFeedback] = useState(null);
  // Fora de `dialog` de propósito: o `AppModal` de inativar usuários fecha a si
  // mesmo depois da ação, e zeraria este modal junto.
  const [allUnlinkedDialog, setAllUnlinkedDialog] = useState(null);

  const leaveScreen = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}`);
  }, [propertyId]);

  useHardwareBack(
    useCallback(() => {
      leaveScreen();
      return true;
    }, [leaveScreen]),
  );

  function applyData({ property: nextProperty, users: nextUsers }) {
    setProperty(nextProperty);
    setUsers(nextUsers);
    // Quem saiu da propriedade não pode continuar selecionado.
    setSelectedIds((current) => {
      const stillLinked = new Set(nextUsers.map((item) => item.id));
      return new Set([...current].filter((userId) => stillLinked.has(userId)));
    });
  }

  /**
   * Relê propriedade e usuários depois de uma ação.
   *
   * Se a ação levou o último usuário, abre a confirmação da inativação (quando
   * a tela veio dela) ou pergunta se quer voltar para a propriedade. Só aqui:
   * abrir a tela de uma propriedade que já não tinha ninguém não é motivo para
   * nenhum dos dois.
   *
   * Nunca rejeita. A ação já foi gravada quando isto roda; se a releitura
   * falhar, tratá-la como erro da ação levaria o usuário a repetir o que já
   * aconteceu. Nesse caso, quem saiu é só retirado da lista que está na tela.
   */
  async function reloadAfterUnlinking(removedIds) {
    let data;

    try {
      data = await fetchLinkedUsersData(propertyId, roles);
    } catch {
      const removed = new Set(removedIds);
      data = {
        property,
        users: users.filter((item) => !removed.has(item.id)),
      };
    }

    applyData(data);
    if (data.property && data.users.length === 0) {
      setAllUnlinkedDialog(
        cameFromInactivation
          ? ALL_UNLINKED_DIALOG.CONFIRM_INACTIVATION
          : ALL_UNLINKED_DIALOG.PROMPT,
      );
    }
  }

  function closeAllUnlinkedDialog() {
    setAllUnlinkedDialog(null);
  }

  async function handleConfirmInactivation() {
    try {
      await inactivateProperty(propertyId, { roles });
    } catch (error) {
      // Alguém vinculou colaboradores depois que a lista esvaziou. Não é falha
      // a mostrar no modal: a lista volta a mostrá-los para serem desvinculados.
      if (error?.code !== "PROPERTY_HAS_LINKED_USERS") throw error;

      closeAllUnlinkedDialog();
      setFeedback({
        type: "error",
        message: `Novos colaboradores foram vinculados a ${property.name}. Desvincule-os para concluir a inativação.`,
      });
      try {
        applyData(await fetchLinkedUsersData(propertyId, roles));
      } catch {
        // A mensagem acima já explica; a lista antiga continua na tela.
      }
      return;
    }

    setAllUnlinkedDialog(ALL_UNLINKED_DIALOG.INACTIVATED);
  }

  useEffect(() => {
    let isMounted = true;

    Promise.all([
      getUserPermissions({ roles }),
      fetchLinkedUsersData(propertyId, roles),
    ])
      .then(([nextPermissions, data]) => {
        if (!isMounted) return;

        applyData(data);
        setPermissions(nextPermissions);

        if (!hasScheduledSwipeHintRef.current && data.users.length) {
          hasScheduledSwipeHintRef.current = true;
          setSwipeHintUserId(data.users[0].id);
        }
      })
      .catch(() => {
        if (isMounted) setLoadError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [propertyId, roles]);

  // Quem casa com a busca, e desses, quem já está na tela. A seleção em massa
  // olha para os primeiros; a lista desenha só os segundos.
  const matchingUsers = useMemo(
    () => filterLinkedUsers(users, query),
    [users, query],
  );
  const displayedUsers = useMemo(
    () => matchingUsers.slice(0, displayLimit),
    [matchingUsers, displayLimit],
  );
  const hiddenCount = matchingUsers.length - displayedUsers.length;
  const selectedCount = selectedIds.size;
  const areAllMatchingSelected =
    matchingUsers.length > 0 &&
    matchingUsers.every((item) => selectedIds.has(item.id));

  const isLoading = !loadError && permissions === null;
  const canUpdateProperty = Boolean(
    permissions?.includes(PERMISSIONS.PROPERTIES_UPDATE),
  );
  // Sem a permissão o serviço nem manda CPF e e-mail; aqui só não se oferece
  // buscar pelo que não veio.
  const canReadPersonalData = Boolean(
    permissions?.includes(PERMISSIONS.COLLABORATORS_PERSONAL_DATA_READ),
  );

  const toggleUser = useCallback((userId) => {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(userId)) next.delete(userId);
      else next.add(userId);
      return next;
    });
  }, []);

  /**
   * Seleciona todos os usuários que casam com a busca — inclusive os que o
   * "Ver mais" ainda não mostrou, senão "todos" dependeria de quanto se rolou.
   * Quem já estava selecionado fora da busca continua selecionado.
   */
  function selectAllMatching() {
    setSelectedIds((current) => {
      const next = new Set(current);
      matchingUsers.forEach((item) => next.add(item.id));
      return next;
    });
  }

  // Uma busca nova é outra lista: recomeça dos primeiros.
  function handleQueryChange(nextQuery) {
    setQuery(nextQuery);
    setDisplayLimit(USERS_PAGE_SIZE);
  }

  function showMoreUsers() {
    setDisplayLimit((current) => current + USERS_PAGE_SIZE);
  }

  /** Limpa a seleção inteira, inclusive o que a busca atual esconde. */
  function clearSelection() {
    setSelectedIds(new Set());
  }

  const isDialogOpen = Boolean(dialog?.isOpen);
  const dialogUserIds = dialog?.userIds ?? [];
  const dialogCount = dialogUserIds.length;
  // Um colaborador só (um arrasto, ou uma seleção de um) é chamado pelo nome.
  const dialogSubject =
    dialogCount === 1
      ? (users.find((item) => item.id === dialogUserIds[0])?.name ??
        pluralizeSelected(1))
      : pluralizeSelected(dialogCount);

  // Os destinos só são buscados na primeira vez que alguém quer mover.
  const loadMoveTargets = useCallback(() => {
    if (hasRequestedMoveTargetsRef.current) return;
    hasRequestedMoveTargetsRef.current = true;

    listProperties({ pageSize: MOVE_TARGETS_PAGE_SIZE })
      .then(({ items }) =>
        setMoveTargets(buildMoveTargetOptions(items, propertyId)),
      )
      .catch(() => setMoveTargets([]));
  }, [propertyId]);

  const openDialog = useCallback(
    (type, userIds, source) => {
      setFeedback(null);
      setDialog({ type, userIds, source, isOpen: true });
      if (type === DIALOG.MOVE) loadMoveTargets();
    },
    [loadMoveTargets],
  );

  function closeDialog() {
    setDialog((current) => current && { ...current, isOpen: false });
  }

  /**
   * Arrastar um colaborador abre a ação só para ele. Com outro modal aberto não
   * abre nada, e a linha devolve o card ao lugar.
   */
  const handleSwipeAction = useCallback(
    (userId, action) => {
      if (isDialogOpen) return false;
      if (action !== DIALOG.MOVE && action !== DIALOG.INACTIVATE) return false;

      openDialog(action, [userId], DIALOG_SOURCE.SWIPE);
      return true;
    },
    [isDialogOpen, openDialog],
  );

  const handleSwipeHintEnd = useCallback(() => setSwipeHintUserId(null), []);

  // A lista só redesenha as linhas quando algo daqui muda: a seleção marca o
  // checkbox, o modal aberto por arrasto decide qual card fica fora do lugar, e
  // a demonstração diz qual card se mexe sozinho.
  const listExtraData = useMemo(
    () => ({ selectedIds, dialog, swipeHintUserId }),
    [selectedIds, dialog, swipeHintUserId],
  );

  async function handleMove(targetPropertyId) {
    const ids = dialogUserIds;
    const targetName =
      moveTargets?.find((option) => option.value === targetPropertyId)?.label ??
      "a propriedade escolhida";

    await moveLinkedUsers(propertyId, ids, targetPropertyId, { roles });
    await reloadAfterUnlinking(ids);

    closeDialog();
    setFeedback({
      type: "success",
      message: `${pluralizeSelected(ids.length)} movido${ids.length === 1 ? "" : "s"} para ${targetName}.`,
    });
  }

  async function handleInactivateUsers() {
    const ids = dialogUserIds;

    try {
      await inactivateLinkedUsers(propertyId, ids, { roles });
    } catch (error) {
      // O `AppModal` não mostra erro; a mensagem vai para o topo da tela.
      setFeedback({ type: "error", message: getUnlinkUsersErrorMessage(error) });
      return;
    }

    await reloadAfterUnlinking(ids);
    setFeedback({
      type: "success",
      message: `${pluralizeSelected(ids.length)} inativado${ids.length === 1 ? "" : "s"}.`,
    });
  }

  const backButton = (
    <BackButton
      accessibilityLabel="Voltar para a propriedade"
      onPress={leaveScreen}
    />
  );

  if (isLoading || loadError || !property || !canUpdateProperty) {
    const message = loadError
      ? "Não foi possível carregar os colaboradores vinculados. Tente novamente em alguns instantes."
      : !property
        ? "Propriedade não encontrada. O registro pode ter sido removido ou o endereço acessado não existe."
        : "Seu perfil não tem permissão para gerenciar colaboradores vinculados.";

    return (
      <View style={[styles.screen, styles.content]}>
        {backButton}
        <View style={styles.feedbackContainer}>
          {isLoading ? (
            <Loading accessibilityLabel="Carregando colaboradores vinculados" />
          ) : (
            <>
              <Text style={styles.feedbackText}>{message}</Text>
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Voltar"
                onPress={leaveScreen}
                size={BUTTON_SIZES.LARGE}
                style={styles.roundedButton}
              />
            </>
          )}
        </View>
      </View>
    );
  }

  const listHeader = (
    <View style={styles.header}>
      {backButton}
      <ScreenHeader
        subtitle="Controle quem está vinculado a esta propriedade. Selecione colaboradores para movê-los para outra propriedade ou inativá-los."
        title="Colaboradores vinculados"
      />

      {cameFromInactivation && users.length ? (
        <View style={[styles.banner, styles.bannerInfo]}>
          <Text style={[styles.bannerText, styles.bannerTextInfo]}>
            Para inativar {property.name}, nenhum colaborador pode continuar
            vinculado.
          </Text>
        </View>
      ) : null}

      <View style={styles.summary}>
        <View style={styles.summaryIcon}>
          <Icon color={colors.brand.primary} name="building" size={20} />
        </View>
        <View style={styles.summaryInfo}>
          <Text numberOfLines={1} style={styles.summaryTitle}>
            {property.name}
          </Text>
          <Text style={styles.summaryDescription}>
            {users.length
              ? describeLinkedUsers(users.length)
              : "Nenhum colaborador vinculado"}
          </Text>
        </View>
      </View>

      {feedback ? (
        <View
          accessibilityLiveRegion="polite"
          accessibilityRole="alert"
          style={[
            styles.banner,
            feedback.type === "error" ? styles.bannerError : styles.bannerSuccess,
          ]}
        >
          <Text
            style={[
              styles.bannerText,
              feedback.type === "error"
                ? styles.bannerTextError
                : styles.bannerTextSuccess,
            ]}
          >
            {feedback.message}
          </Text>
        </View>
      ) : null}

      {users.length ? (
        <>
          <SearchField
            onChangeText={handleQueryChange}
            placeholder={
              canReadPersonalData
                ? "Buscar por nome, CPF, e-mail ou setor"
                : "Buscar por nome ou setor"
            }
            style={styles.search}
            value={query}
          />
          <View style={styles.selectionRow}>
            <View style={styles.selectionButtons}>
              <Button
                accessibilityLabel={
                  query.trim()
                    ? `Selecionar os ${matchingUsers.length} colaboradores encontrados`
                    : `Selecionar todos os ${users.length} colaboradores`
                }
                buttonStyle={BUTTON_STYLES.OUTLINE}
                disabled={!matchingUsers.length || areAllMatchingSelected}
                iconLeft="check"
                iconSize={12}
                label={
                  query.trim()
                    ? `Selecionar encontrados (${matchingUsers.length})`
                    : "Selecionar todos"
                }
                onPress={selectAllMatching}
                size={BUTTON_SIZES.SMALL}
                style={styles.selectionButton}
              />
              <Button
                buttonStyle={BUTTON_STYLES.CLEAR}
                disabled={!selectedCount}
                label="Limpar seleção"
                onPress={clearSelection}
                size={BUTTON_SIZES.SMALL}
                style={styles.selectionButton}
              />
            </View>
            <ListStatus
              displayedCount={displayedUsers.length}
              matchingCount={matchingUsers.length}
            />
          </View>
        </>
      ) : null}
    </View>
  );

  const emptyState = users.length ? (
    <Text style={styles.feedbackText}>
      Nenhum colaborador encontrado para a busca.
    </Text>
  ) : (
    // Neutro: quem acabou de esvaziar a lista recebe a pergunta de voltar; quem
    // abriu uma propriedade que já não tinha ninguém só fica sabendo disso.
    <View style={styles.emptyCard}>
      <Text style={styles.emptyTitle}>Nenhum colaborador vinculado</Text>
      <Text style={styles.feedbackText}>
        {property.name} não tem colaboradores vinculados no momento.
      </Text>
    </View>
  );

  // O status se repete no fim para quem rolou a lista não precisar voltar ao
  // topo para saber quantos já vê.
  const listFooter = displayedUsers.length ? (
    <View style={styles.footer}>
      {hiddenCount > 0 ? (
        <Button
          accessibilityHint={`Mostra mais ${Math.min(USERS_PAGE_SIZE, hiddenCount)} colaboradores`}
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label="Ver mais"
          onPress={showMoreUsers}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.roundedButton}
        />
      ) : null}
      <ListStatus
        displayedCount={displayedUsers.length}
        matchingCount={matchingUsers.length}
      />
    </View>
  ) : null;

  return (
    <View style={styles.screen}>
      {/* A busca fica no cabeçalho da lista: a rolagem precisa ser a do
          container para centralizá-la acima do teclado. */}
      <KeyboardAwareFlatList
        ItemSeparatorComponent={ListSeparator}
        ListEmptyComponent={emptyState}
        ListFooterComponent={listFooter}
        ListHeaderComponent={listHeader}
        contentContainerStyle={styles.content}
        data={displayedUsers}
        // Espaço para a barra de ações não cobrir o fim da lista. Vai por aqui,
        // e não pelo `paddingBottom`, porque o container soma o teclado a ele.
        extraBottomInset={
          (selectedCount ? ACTION_BAR_SPACE : 24) + insets.bottom
        }
        extraData={listExtraData}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <LinkedUserRow
            onSwipeAction={handleSwipeAction}
            onSwipeHintEnd={handleSwipeHintEnd}
            onToggle={toggleUser}
            selected={selectedIds.has(item.id)}
            showSwipeHint={item.id === swipeHintUserId}
            // O card arrastado fica fora do lugar enquanto o modal dele está
            // aberto, e volta quando fecha.
            swipedAction={
              isDialogOpen &&
              dialog.source === DIALOG_SOURCE.SWIPE &&
              dialog.userIds[0] === item.id
                ? dialog.type
                : null
            }
            user={item}
          />
        )}
        showsVerticalScrollIndicator={false}
      />

      {selectedCount ? (
        <View
          style={[styles.actionBar, { paddingBottom: Math.max(insets.bottom, 16) }]}
        >
          <View style={styles.actionBarHeader}>
            <Text style={styles.actionBarLabel}>
              {pluralizeSelected(selectedCount)} selecionado
              {selectedCount === 1 ? "" : "s"}
            </Text>
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              label="Limpar seleção"
              onPress={clearSelection}
              size={BUTTON_SIZES.TINY}
              style={styles.clearInlineButton}
            />
          </View>
          <View style={styles.actionBarButtons}>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              iconColor={colors.status.danger}
              iconLeft="minus-circle"
              iconSize={16}
              label="Inativar"
              onPress={() =>
                openDialog(
                  DIALOG.INACTIVATE,
                  [...selectedIds],
                  DIALOG_SOURCE.SELECTION,
                )
              }
              size={BUTTON_SIZES.MEDIUM}
              style={[styles.actionButton, styles.dangerOutline]}
              textStyle={styles.dangerText}
            />
            <Button
              label="Mover"
              onPress={() =>
                openDialog(
                  DIALOG.MOVE,
                  [...selectedIds],
                  DIALOG_SOURCE.SELECTION,
                )
              }
              size={BUTTON_SIZES.MEDIUM}
              style={styles.actionButton}
            />
          </View>
        </View>
      ) : null}

      <MoveUsersModal
        getErrorMessage={getUnlinkUsersErrorMessage}
        onConfirm={handleMove}
        onRequestClose={closeDialog}
        options={moveTargets}
        selectedCount={dialogCount}
        visible={isDialogOpen && dialog.type === DIALOG.MOVE}
      />

      <AppModal
        description={`${dialogSubject} ${dialogCount === 1 ? "perde" : "perdem"} o acesso e ${dialogCount === 1 ? "deixa" : "deixam"} de constar em ${property.name}.`}
        iconName="alert"
        onRequestClose={closeDialog}
        primaryAction={{
          label: "Inativar colaboradores",
          buttonStyle: BUTTON_STYLES.DANGER,
          onPress: handleInactivateUsers,
        }}
        secondaryAction={{ label: "Cancelar" }}
        title={
          dialogCount === 1
            ? "Inativar colaborador?"
            : "Inativar colaboradores?"
        }
        visible={isDialogOpen && dialog.type === DIALOG.INACTIVATE}
      />

      <AppModal
        description={`${property.name} não tem mais colaboradores vinculados. Deseja voltar para a propriedade?`}
        iconName="confirmed"
        onRequestClose={closeAllUnlinkedDialog}
        primaryAction={{
          label: "Voltar para a propriedade",
          onPress: leaveScreen,
        }}
        secondaryAction={{ label: "Continuar aqui" }}
        title="Todos os colaboradores foram desvinculados"
        // Nunca aberta junto com o modal da ação que acabou de rodar.
        visible={
          allUnlinkedDialog === ALL_UNLINKED_DIALOG.PROMPT && !isDialogOpen
        }
      />

      <InactivatePropertyModal
        onConfirm={handleConfirmInactivation}
        onRequestClose={closeAllUnlinkedDialog}
        propertyName={property.name}
        visible={
          allUnlinkedDialog === ALL_UNLINKED_DIALOG.CONFIRM_INACTIVATION &&
          !isDialogOpen
        }
      />

      {/* Uma propriedade inativa não tem mais colaboradores a controlar: fechar
          este aviso, de qualquer jeito, volta para os detalhes, que recarregam
          ao ganhar foco e já mostram "Inativa". */}
      <AppModal
        description={`${property.name} agora consta como inativa.`}
        iconName="confirmed"
        onRequestClose={leaveScreen}
        primaryAction={{ label: "Voltar para a propriedade" }}
        title="Propriedade inativada"
        visible={allUnlinkedDialog === ALL_UNLINKED_DIALOG.INACTIVATED}
      />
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
  },
  header: { gap: 16, marginBottom: 12 },
  summary: {
    padding: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  summaryIcon: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
    backgroundColor: colors.surface.tint,
  },
  summaryInfo: { flex: 1, minWidth: 0, gap: 2 },
  summaryTitle: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  summaryDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  banner: { padding: 12, borderRadius: 10 },
  bannerSuccess: { backgroundColor: colors.status.successBackground },
  bannerError: { backgroundColor: colors.status.warningBackground },
  bannerText: { ...typography.p, ...fontVariants.inter.medium },
  bannerTextSuccess: { color: colors.status.successText },
  bannerTextError: { color: colors.status.warningText },
  bannerInfo: { backgroundColor: colors.surface.tintStrong },
  bannerTextInfo: { color: colors.brand.primary },
  search: { flex: 0 },
  selectionRow: { gap: 10 },
  // "Selecionar todos" numa ponta e "Limpar seleção" na outra.
  selectionButtons: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  selectionButton: { alignSelf: "auto", borderRadius: 8 },
  listStatusText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.subtle,
  },
  footer: { marginTop: 12, gap: 10 },
  actionBarHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  clearInlineButton: { alignSelf: "auto", paddingHorizontal: 4 },
  separator: { height: 8 },
  feedbackContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
    gap: 16,
  },
  feedbackText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  roundedButton: { borderRadius: 8 },
  emptyCard: {
    padding: 24,
    alignItems: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  emptyTitle: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  actionBar: {
    position: "absolute",
    right: 0,
    bottom: 0,
    left: 0,
    paddingHorizontal: 16,
    paddingTop: 12,
    // Separa a linha "N selecionados / Limpar seleção" dos botões Inativar e
    // Mover — os dois únicos filhos da barra.
    gap: ACTION_BAR_ROW_GAP,
    borderTopWidth: 1,
    borderTopColor: colors.border.default,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  actionBarLabel: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  actionBarButtons: {
    flexDirection: "row",
    gap: 12,
    marginBottom: ACTION_BAR_BOTTOM_MARGIN,
  },
  actionButton: { flex: 1, borderRadius: 8 },
  dangerOutline: { borderColor: colors.status.dangerBorder },
  dangerText: { color: colors.status.danger },
});
