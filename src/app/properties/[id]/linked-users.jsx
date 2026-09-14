import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareFlatList from "@/components/layout/KeyboardAwareFlatList";
import AppModal from "@/components/ui/AppModal";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SearchField from "@/components/ui/SearchField";
import LinkedUserRow from "@/features/properties/components/LinkedUserRow";
import MoveUsersModal from "@/features/properties/components/MoveUsersModal";
import {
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
  listProperties,
  listPropertyLinkedUsers,
  moveLinkedUsers,
} from "@/services/properties/properties-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// ESBOÇO. Ainda não há desenho desta tela: a estrutura cobre o fluxo — listar,
// selecionar, mover ou inativar e voltar para inativar a propriedade — para ser
// refinada depois.

const DIALOG = Object.freeze({ MOVE: "move", INACTIVATE: "inactivate" });

// Grande o bastante para trazer todas as propriedades como destino. Quando
// houver endpoint, trocar por uma busca paginada como a de responsáveis.
const MOVE_TARGETS_PAGE_SIZE = 1000;

// Quantos usuários aparecem de início, e quantos cada "Ver mais" acrescenta.
const USERS_PAGE_SIZE = 10;

// Respiro abaixo dos botões da barra de ações do rodapé.
const ACTION_BAR_BOTTOM_MARGIN = 20;

// Altura aproximada da barra de ações do rodapé, reservada no fim da lista.
const ACTION_BAR_SPACE = 140 + ACTION_BAR_BOTTOM_MARGIN;

function ListSeparator() {
  return <View style={styles.separator} />;
}

function pluralizeSelected(count) {
  return count === 1 ? "1 usuário" : `${count} usuários`;
}

function describeSelection(count) {
  if (count === 0) return "Nenhum usuário selecionado";

  return `${pluralizeSelected(count)} selecionado${count === 1 ? "" : "s"}`;
}

/**
 * Quantos usuários estão na tela e quantos foram selecionados, lado a lado.
 * Aparece acima e abaixo da lista, sempre com as duas informações: uma não
 * substitui a outra.
 */
function ListStatus({ displayedCount, matchingCount, selectedCount }) {
  return (
    <View style={styles.listStatus}>
      <Text style={styles.listStatusText}>
        Exibindo {displayedCount} de {matchingCount}
      </Text>
      <Text
        style={[
          styles.listStatusText,
          selectedCount > 0 && styles.listStatusTextSelected,
        ]}
      >
        {describeSelection(selectedCount)}
      </Text>
    </View>
  );
}

/**
 * Propriedade e usuários vinculados, lidos juntos. Sem propriedade não há o que
 * listar: a tela mostra "não encontrada" em vez de tratar o 404 dos usuários
 * como falha de carregamento.
 */
async function fetchLinkedUsersData(propertyId) {
  const property = await getPropertyById(propertyId);
  const users = property ? await listPropertyLinkedUsers(propertyId) : [];

  return { property, users };
}

export default function PropertyLinkedUsersScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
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
  const [dialog, setDialog] = useState(null);
  const [moveTargets, setMoveTargets] = useState(null);
  const [feedback, setFeedback] = useState(null);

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

  async function reload() {
    applyData(await fetchLinkedUsersData(propertyId));
  }

  useEffect(() => {
    let isMounted = true;

    Promise.all([
      getUserPermissions({ roles }),
      fetchLinkedUsersData(propertyId),
    ])
      .then(([nextPermissions, data]) => {
        if (!isMounted) return;

        applyData(data);
        setPermissions(nextPermissions);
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

  function openMoveDialog() {
    setFeedback(null);
    setDialog(DIALOG.MOVE);

    // Os destinos só são buscados na primeira vez que alguém quer mover.
    if (moveTargets === null) {
      listProperties({ pageSize: MOVE_TARGETS_PAGE_SIZE })
        .then(({ items }) =>
          setMoveTargets(buildMoveTargetOptions(items, propertyId)),
        )
        .catch(() => setMoveTargets([]));
    }
  }

  async function handleMove(targetPropertyId) {
    const ids = [...selectedIds];
    const targetName =
      moveTargets?.find((option) => option.value === targetPropertyId)?.label ??
      "a propriedade escolhida";

    await moveLinkedUsers(propertyId, ids, targetPropertyId, { roles });
    await reload();

    setDialog(null);
    setFeedback({
      type: "success",
      message: `${pluralizeSelected(ids.length)} movido${ids.length === 1 ? "" : "s"} para ${targetName}.`,
    });
  }

  async function handleInactivateUsers() {
    const ids = [...selectedIds];

    try {
      await inactivateLinkedUsers(propertyId, ids, { roles });
      await reload();
      setFeedback({
        type: "success",
        message: `${pluralizeSelected(ids.length)} inativado${ids.length === 1 ? "" : "s"}.`,
      });
    } catch (error) {
      // O `AppModal` não mostra erro; a mensagem vai para o topo da tela.
      setFeedback({ type: "error", message: getUnlinkUsersErrorMessage(error) });
    }
  }

  const breadcrumb = (
    <Breadcrumb
      items={[
        {
          key: "properties",
          label: "Propriedades",
          onPress: () => router.dismissTo("/properties"),
        },
        {
          key: "details",
          label: property?.name || "Propriedade",
          onPress: leaveScreen,
        },
        { key: "linked-users", label: "Usuários vinculados" },
      ]}
    />
  );

  if (isLoading || loadError || !property || !canUpdateProperty) {
    const message = loadError
      ? "Não foi possível carregar os usuários vinculados. Tente novamente em alguns instantes."
      : !property
        ? "Propriedade não encontrada. O registro pode ter sido removido ou o endereço acessado não existe."
        : "Seu perfil não tem permissão para desvincular usuários.";

    return (
      <View style={[styles.screen, styles.content]}>
        {breadcrumb}
        <View style={styles.feedbackContainer}>
          {isLoading ? (
            <Loading accessibilityLabel="Carregando usuários vinculados" />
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
      {breadcrumb}
      <ScreenHeader
        subtitle={`Para inativar ${property.name}, nenhum usuário pode continuar vinculado. Selecione os usuários e escolha entre inativá-los ou movê-los para outra propriedade.`}
        title="Desvincular usuários"
      />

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
              ? `Ainda ${users.length === 1 ? "resta" : "restam"} ${describeLinkedUsers(users.length)}`
              : "Nenhum usuário vinculado"}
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
            placeholder="Buscar por nome, e-mail ou setor"
            style={styles.search}
            value={query}
          />
          <View style={styles.selectionRow}>
            <View style={styles.selectionButtons}>
              <Button
                accessibilityLabel={
                  query.trim()
                    ? `Selecionar os ${matchingUsers.length} usuários encontrados`
                    : `Selecionar todos os ${users.length} usuários`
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
              selectedCount={selectedCount}
            />
          </View>
        </>
      ) : null}
    </View>
  );

  const emptyState = users.length ? (
    <Text style={styles.feedbackText}>Nenhum usuário encontrado para a busca.</Text>
  ) : (
    <View style={styles.doneCard}>
      <Icon name="confirmed" size={56} />
      <Text style={styles.doneTitle}>Tudo pronto para inativar</Text>
      <Text style={styles.feedbackText}>
        {property.name} não tem mais usuários vinculados. Volte aos detalhes e
        toque em Inativar para concluir.
      </Text>
      <Button
        label="Voltar para a propriedade"
        onPress={leaveScreen}
        size={BUTTON_SIZES.LARGE}
        style={styles.roundedButton}
      />
    </View>
  );

  // O status se repete no fim para quem rolou a lista não precisar voltar ao
  // topo para saber quantos já vê e quantos selecionou.
  const listFooter = displayedUsers.length ? (
    <View style={styles.footer}>
      {hiddenCount > 0 ? (
        <Button
          accessibilityHint={`Mostra mais ${Math.min(USERS_PAGE_SIZE, hiddenCount)} usuários`}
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
        selectedCount={selectedCount}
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
        extraData={selectedIds}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <LinkedUserRow
            onToggle={toggleUser}
            selected={selectedIds.has(item.id)}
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
              onPress={() => {
                setFeedback(null);
                setDialog(DIALOG.INACTIVATE);
              }}
              size={BUTTON_SIZES.MEDIUM}
              style={[styles.actionButton, styles.dangerOutline]}
              textStyle={styles.dangerText}
            />
            <Button
              label="Mover"
              onPress={openMoveDialog}
              size={BUTTON_SIZES.MEDIUM}
              style={styles.actionButton}
            />
          </View>
        </View>
      ) : null}

      <MoveUsersModal
        getErrorMessage={getUnlinkUsersErrorMessage}
        onConfirm={handleMove}
        onRequestClose={() => setDialog(null)}
        options={moveTargets}
        selectedCount={selectedCount}
        visible={dialog === DIALOG.MOVE}
      />

      <AppModal
        description={`${pluralizeSelected(selectedCount)} ${selectedCount === 1 ? "perde" : "perdem"} o acesso e ${selectedCount === 1 ? "deixa" : "deixam"} de constar em ${property.name}.`}
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          label: "Inativar usuários",
          buttonStyle: BUTTON_STYLES.DANGER,
          onPress: handleInactivateUsers,
        }}
        secondaryAction={{ label: "Cancelar" }}
        title={
          selectedCount === 1 ? "Inativar usuário?" : "Inativar usuários?"
        }
        visible={dialog === DIALOG.INACTIVATE}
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
  listStatus: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  listStatusText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.subtle,
  },
  listStatusTextSelected: {
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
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
  doneCard: {
    padding: 24,
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  doneTitle: {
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
    gap: 10,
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
