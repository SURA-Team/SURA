import { LinearGradient } from "expo-linear-gradient";
import { router, usePathname } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Animated,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import useMyName from "@/hooks/useMyName";
import useUserPermissions from "@/hooks/useUserPermissions";
import { LINK_MENU_PERMISSIONS } from "@/services/permissions/permissions-service";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import Logo from "@/components/ui/Logo";
import NotificationBell from "@/features/notifications/components/NotificationBell";
import { formatBellCount } from "@/features/notifications/notification-list-model";
import useTeamAccess from "@/features/tasks/team/useTeamAccess";
import { useTasksNewsCount } from "@/features/tasks/useTasksNews";
import { colors, fontVariants, typography } from "@/theme";

// Altura sem a área segura. No NOTIF 40.01 ela é maior porque o espaço a mais no topo
// simula a barra do celular.
const HEADER_CONTENT_HEIGHT = 104;
const HEADER_RADIUS = 16;

// Inclua novas telas aqui somente quando a respectiva rota for implementada.
const AVAILABLE_SCREENS = [
  { key: "home", label: "Tela Inicial", icon: "home", path: "/home" },
  {
    key: "structures",
    label: "Estruturas",
    icon: "tree-structure",
    children: [
      {
        key: "properties",
        label: "Propriedades",
        icon: "building",
        path: "/properties",
        permission: "structures.properties.read",
      },
      {
        key: "sectors",
        label: "Setores",
        icon: "list",
        path: "/sectors",
        permission: "structures.sectors.read",
      },
      {
        key: "job-titles",
        label: "Cargos",
        icon: "user",
        path: "/job-titles",
        permission: "structures.jobTitles.read",
      },
    ],
  },
  // Aparece com qualquer uma das leituras dos tipos de vínculo (seção 6 da
  // Matriz de permissões; VINC 01), sem a de perfis, que em Vínculos é só do
  // `admin`.
  {
    key: "links",
    label: "Vínculos",
    icon: "link",
    path: "/links",
    anyPermission: LINK_MENU_PERMISSIONS,
  },
  {
    key: "users",
    label: "Usuários",
    icon: "users",
    path: "/users",
    permission: "users.users.read",
  },
  {
    key: "files",
    label: "Arquivos",
    icon: "folder",
    path: "/files",
    permission: "files.files.read",
  },
  // Sem permissão: a lista de conversas exige só a autenticação, e todo
  // colaborador ativo participa ao menos do canal geral (SPEC-022).
  { key: "chat", label: "Chat", icon: "thread", path: "/chat" },
  // Tarefas (SPEC-037, TAR 37.07 e 37.08): Minhas tarefas, sem ícone, com o
  // contador das tarefas com aviso não lido. Abaixo dela, o Painel da equipe, só
  // para quem é gestor de alguma equipe (SPEC-038, TAR 38.07; `getTeamAccess`).
  {
    key: "tasks",
    label: "Tarefas",
    icon: "task",
    children: [
      {
        key: "my-tasks",
        label: "Minhas tarefas",
        path: "/tasks",
        permission: "tasks.tasks.read",
        counter: "tasksNews",
      },
      {
        key: "team-panel",
        label: "Painel da equipe",
        path: "/tasks/team",
        permission: "tasks.tasks.read",
        onlyTeamManager: true,
      },
    ],
  },
];

/**
 * A entrada da seção que corresponde à tela atual: a de caminho mais longo, para que
 * `/tasks/team` acenda o Painel da equipe, e não Minhas tarefas.
 */
function activeChildKeyOf(children, pathname) {
  const matches = (children ?? []).filter(
    (child) => pathname === child.path || pathname.startsWith(`${child.path}/`),
  );
  matches.sort((first, second) => second.path.length - first.path.length);
  return matches[0]?.key ?? null;
}

/** Leitura da entrada com o contador; o número na tela pode ser "99+". */
function counterAccessibilityLabel(label, count) {
  if (!count) return label;
  return count === 1
    ? `${label}, 1 tarefa com novidade`
    : `${label}, ${count} tarefas com novidade`;
}

/** Ao abrir o menu, fica expandida só a seção que contém a tela atual. */
function expandedSectionsAt(pathname) {
  return Object.fromEntries(
    AVAILABLE_SCREENS.filter((screen) => screen.children).map((screen) => [
      screen.key,
      screen.children.some((child) => pathname.startsWith(child.path)),
    ]),
  );
}

function Brand() {
  return (
    <View style={styles.brand}>
      <Logo
        background
        backgroundColor={colors.surface.brandMark}
        backgroundRadius={15}
        iconColor={colors.palette.primary[400]}
        iconSize={29}
        size={46}
      />
      {/* Com a letra grande do sistema, o texto cresce até o espaço ao lado dos botões. */}
      <View style={styles.brandText}>
        <Text adjustsFontSizeToFit numberOfLines={1} style={styles.brandName}>
          S.U.R.A.
        </Text>
        <Text adjustsFontSizeToFit numberOfLines={1} style={styles.brandSubtitle}>
          Rede Andrade
        </Text>
      </View>
    </View>
  );
}

// À esquerda, a área de toque para no meio do espaço de 4 até o sino, sem cobri-lo.
const ROUND_BUTTON_HIT_SLOP = { top: 8, right: 8, bottom: 8, left: 2 };

function RoundButton({ icon, label, onPress, style }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      disabled={!onPress}
      hitSlop={ROUND_BUTTON_HIT_SLOP}
      onPress={onPress}
      style={({ pressed }) => [
        styles.roundButton,
        style,
        pressed && styles.buttonPressed,
      ]}
    >
      <Icon name={icon} size={20} color={colors.text.onBrand} />
    </Pressable>
  );
}

function UserCard({ name, user, onLogoutPress }) {
  // `role` não é cargo: designa o papel de autorização (ADR-020).
  const detail = user?.position || user?.email || "Dados não informados";
  const initials =
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase() || "U";

  return (
    <View style={styles.userCard}>
      <View style={styles.avatar}>
        {/* Com a letra grande do sistema, as iniciais sairiam do círculo. O nome, ao lado,
            continua crescendo. */}
        <Text allowFontScaling={false} style={styles.avatarText}>{initials}</Text>
        <View style={styles.onlineDot} />
      </View>
      <View style={styles.userText}>
        <Text numberOfLines={1} style={styles.userName}>
          {name}
        </Text>
        <Text numberOfLines={1} style={styles.userDetail}>
          {detail}
        </Text>
      </View>
      <Pressable
        accessibilityHint="Abre as opções da conta"
        accessibilityLabel="Sair da conta"
        accessibilityRole="button"
        hitSlop={6}
        onPress={onLogoutPress}
        style={({ pressed }) => [
          styles.logoutIconButton,
          pressed && styles.buttonPressed,
        ]}
      >
        <Icon name="logout" size={20} color={colors.text.onBrand} />
      </Pressable>
    </View>
  );
}

/**
 * "Opções da conta", por cima do menu e na janela dele: no iPhone, uma segunda janela não abre com o menu aberto.
 */
function AccountOptions({ visible, onClose, onLogout, isLoggingOut }) {
  const [opacity] = useState(() => new Animated.Value(0));
  // Enquanto some aos poucos, continua com o que mostrava.
  const [shown, setShown] = useState(null);
  const content = isLoggingOut ? "loading" : "card";
  if (visible && shown !== content) setShown(content);

  useEffect(() => {
    Animated.timing(opacity, {
      toValue: visible ? 1 : 0,
      duration: 200,
      useNativeDriver: false,
    }).start(({ finished }) => {
      if (finished && !visible) setShown(null);
    });
  }, [opacity, visible]);

  if (!shown) return null;

  return (
    <Animated.View
      accessibilityViewIsModal={visible}
      pointerEvents={visible ? "auto" : "none"}
      style={[
        StyleSheet.absoluteFill,
        styles.modalOverlay,
        shown === "loading" && styles.loadingOverlay,
        { opacity },
      ]}
      testID="account-options"
    >
      {shown === "loading" ? (
        <Loading accessibilityLabel="Saindo da conta" />
      ) : (
        <View accessibilityRole="alert" style={styles.modalCard}>
          <Text style={styles.modalTitle}>Opções da conta</Text>

          <Pressable
            accessibilityRole="button"
            onPress={onLogout}
            style={({ pressed }) => [
              styles.logoutButton,
              pressed && styles.buttonPressed,
            ]}
          >
            <Text style={styles.logoutButtonText}>Sair da conta</Text>
          </Pressable>

          <Pressable
            accessibilityRole="button"
            onPress={onClose}
            style={({ pressed }) => [
              styles.closeModalButton,
              pressed && styles.buttonPressed,
            ]}
          >
            <Text style={styles.closeModalButtonText}>Fechar</Text>
          </Pressable>
        </View>
      )}
    </Animated.View>
  );
}

/**
 * Cabeçalho do app, com o sino e o menu. Existe um só, no `AppShell`, e ele continua o
 * mesmo quando a tela muda: o que depende da tela ou pode mudar é visto ao abrir o menu.
 *
 * @param {boolean} [hasShadow] `false` nas telas com uma barra branca logo abaixo, que
 *   no Figma cobre a sombra, como a conversa (CHAT 24.01).
 */
export default function AppHeader({ user, permissions, onLogout, hasShadow = true }) {
  const pathname = usePathname();
  const name = useMyName() ?? "Usuário";
  // A tela em que o menu foi aberto; `null` com ele fechado.
  const [menuPathname, setMenuPathname] = useState(null);
  const isMenuVisible = menuPathname !== null;
  const requestedPermissions = useUserPermissions({ isVisible: isMenuVisible });
  const effectivePermissions = permissions ?? requestedPermissions;
  const { height: screenHeight } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const usesEdgeToEdgeInsets = insets.top > 0;
  const collapsedHeight = insets.top + HEADER_CONTENT_HEIGHT;
  const headerTopLayoutStyle = {
    height: collapsedHeight,
    paddingTop: insets.top,
  };
  const [expansion] = useState(() => new Animated.Value(0));
  const tasksNewsCount = useTasksNewsCount({ isVisible: isMenuVisible });
  const counters = { tasksNews: tasksNewsCount };
  const { isManager: isTeamManager } = useTeamAccess({
    user,
    isVisible: isMenuVisible,
    enabled: effectivePermissions.includes("tasks.tasks.read"),
  });
  const [isAccountRequested, setIsAccountRequested] = useState(false);
  // Quando a tela muda, o menu começa a fechar, e as opções da conta somem com ele.
  const isAccountOpen = isAccountRequested && menuPathname === pathname;
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [overlayHeight, setOverlayHeight] = useState(screenHeight);
  const [expandedSections, setExpandedSections] = useState({});

  const visibleScreens = useMemo(
    () =>
      AVAILABLE_SCREENS.map((screen) => ({
        ...screen,
        children: screen.children?.filter(
          (child) =>
            (!child.permission ||
              effectivePermissions.includes(child.permission)) &&
            (!child.onlyTeamManager || isTeamManager),
        ),
      })).filter(
        (screen) =>
          (!screen.permission || effectivePermissions.includes(screen.permission)) &&
          (!screen.anyPermission ||
            screen.anyPermission.some((permission) => effectivePermissions.includes(permission))) &&
          (!screen.children || screen.children.length > 0),
      ),
    [effectivePermissions, isTeamManager],
  );

  function toggleSection(key) {
    setExpandedSections((current) => ({ ...current, [key]: !current[key] }));
  }

  function navigateTo(path) {
    if (path !== pathname) router.replace(path);
    closeMenu();
  }

  function openMenu() {
    expansion.stopAnimation();
    expansion.setValue(0);
    setExpandedSections(expandedSectionsAt(pathname));
    setIsAccountRequested(false);
    setMenuPathname(pathname);

    requestAnimationFrame(() => {
      Animated.timing(expansion, {
        toValue: 1,
        duration: 320,
        useNativeDriver: false,
      }).start();
    });
  }

  const closeMenu = useCallback(() => {
    expansion.stopAnimation();
    Animated.timing(expansion, {
      toValue: 0,
      duration: 260,
      useNativeDriver: false,
    }).start(({ finished }) => {
      if (finished) setMenuPathname(null);
    });
  }, [expansion]);

  // Montar a tela nova ocupa o aparelho, e o menu sumiria de uma vez. Com ela pronta, o
  // fechamento recomeça e aparece inteiro. Vale também para um aviso tocado com o menu aberto.
  useEffect(() => {
    if (menuPathname !== null && menuPathname !== pathname) closeMenu();
  }, [closeMenu, menuPathname, pathname]);

  const animatedHeight = expansion.interpolate({
    inputRange: [0, 1],
    outputRange: [collapsedHeight, overlayHeight],
  });
  const animatedRadius = expansion.interpolate({
    inputRange: [0, 1],
    outputRange: [HEADER_RADIUS, 0],
  });
  const expandedContentOpacity = expansion.interpolate({
    inputRange: [0, 0.35, 1],
    outputRange: [0, 0, 1],
  });

  async function handleLogout() {
    if (isLoggingOut) return;

    setIsLoggingOut(true);
    try {
      await onLogout?.();
      setIsAccountRequested(false);
      closeMenu();
    } finally {
      setIsLoggingOut(false);
    }
  }

  /** O voltar do aparelho: primeiro as opções da conta, depois o menu. */
  function goBack() {
    if (isLoggingOut) return;
    if (isAccountOpen) setIsAccountRequested(false);
    else closeMenu();
  }

  return (
    <>
      <View
        style={[
          styles.collapsedHeader,
          hasShadow && styles.headerShadow,
          { height: collapsedHeight },
        ]}
        testID="app-header-bar"
      >
        <View
          style={[styles.headerTop, headerTopLayoutStyle]}
        >
          <Brand />
          {/* Sino à esquerda do menu (NOTIF 40.01 e 40.02; SPEC-040). */}
          <View style={styles.headerActions}>
            <NotificationBell />
            <RoundButton icon="menu" label="Abrir menu" onPress={openMenu} />
          </View>
        </View>
      </View>

      <Modal
        animationType="none"
        navigationBarTranslucent={usesEdgeToEdgeInsets && insets.bottom > 0}
        onRequestClose={goBack}
        statusBarTranslucent={usesEdgeToEdgeInsets}
        transparent
        visible={isMenuVisible}
      >
        <View
          onLayout={(event) =>
            setOverlayHeight(event.nativeEvent.layout.height)
          }
          style={styles.menuOverlay}
        >
          <Animated.View
            // Com as opções da conta por cima, o leitor de tela não lê o menu.
            aria-hidden={isAccountOpen}
            style={[
              styles.expandingHeader,
              {
                height: animatedHeight,
                borderBottomLeftRadius: animatedRadius,
                borderBottomRightRadius: animatedRadius,
              },
            ]}
          >
            {/* O menu aberto tem degradê (TAR 38.07); ele surge aos poucos, para a cor
                não pular em relação à barra, que é lisa. */}
            <Animated.View
              style={[StyleSheet.absoluteFill, { opacity: expandedContentOpacity }]}
            >
              <LinearGradient
                colors={colors.gradients.header.colors}
                start={colors.gradients.header.start}
                end={colors.gradients.header.end}
                style={StyleSheet.absoluteFill}
              />
            </Animated.View>

            <View
              style={[styles.headerTop, headerTopLayoutStyle]}
            >
              <Brand />
              <RoundButton
                icon="x"
                label="Fechar menu"
                onPress={closeMenu}
                style={styles.closeMenuButton}
              />
            </View>

            <Animated.View
              style={[
                styles.expandedContent,
                { opacity: expandedContentOpacity },
              ]}
            >
              <ScrollView
                bounces={false}
                contentContainerStyle={[
                  styles.expandedScrollContent,
                  { paddingBottom: Math.max(28, insets.bottom + 12) },
                ]}
                showsVerticalScrollIndicator={false}
              >
                <View style={styles.menuContent}>
                  {visibleScreens.map((screen) => {
                    const hasChildren = Boolean(screen.children);
                    const isExpanded = Boolean(expandedSections[screen.key]);
                    const isActive = screen.path === pathname;

                    return (
                      <View key={screen.key}>
                        <Pressable
                          accessibilityRole="button"
                          accessibilityState={{
                            expanded: hasChildren ? isExpanded : undefined,
                            selected: isActive,
                          }}
                          onPress={() =>
                            hasChildren
                              ? toggleSection(screen.key)
                              : navigateTo(screen.path)
                          }
                          style={({ pressed }) => [
                            styles.menuItem,
                            isActive && styles.menuItemActive,
                            pressed && styles.buttonPressed,
                          ]}
                        >
                          <Icon name={screen.icon} size={20} color={colors.text.onBrand} />
                          <Text style={styles.menuLabel}>{screen.label}</Text>
                          {hasChildren && (
                            <Icon
                              color={colors.text.onBrand}
                              name={isExpanded ? "chevron-up" : "chevron-down"}
                              size={20}
                              style={styles.sectionArrow}
                            />
                          )}
                        </Pressable>

                        {hasChildren && isExpanded && (
                          <View style={styles.submenu}>
                            {screen.children.map((child) => {
                              const isChildActive =
                                activeChildKeyOf(screen.children, pathname) === child.key;
                              const count = child.counter ? counters[child.counter] : 0;
                              const countText = formatBellCount(count);
                              return (
                                <Pressable
                                  accessibilityLabel={counterAccessibilityLabel(child.label, count)}
                                  accessibilityRole="button"
                                  accessibilityState={{
                                    selected: isChildActive,
                                  }}
                                  key={child.key}
                                  onPress={() => navigateTo(child.path)}
                                  style={({ pressed }) => [
                                    styles.submenuItem,
                                    isChildActive && styles.submenuItemActive,
                                    pressed && styles.buttonPressed,
                                  ]}
                                >
                                  {child.icon ? (
                                    <Icon
                                      name={child.icon}
                                      size={20}
                                      color={
                                        isChildActive
                                          ? colors.text.onBrand
                                          : colors.text.onBrandSubitem
                                      }
                                    />
                                  ) : null}
                                  <Text
                                    style={[
                                      styles.submenuLabel,
                                      isChildActive && styles.submenuLabelActive,
                                    ]}
                                  >
                                    {child.label}
                                  </Text>
                                  {countText ? (
                                    <View
                                      accessible={false}
                                      style={styles.submenuCounter}
                                      testID={`menu-counter-${child.key}`}
                                    >
                                      <Text style={styles.submenuCounterText}>{countText}</Text>
                                    </View>
                                  ) : null}
                                </Pressable>
                              );
                            })}
                          </View>
                        )}
                      </View>
                    );
                  })}
                </View>

                <UserCard
                  name={name}
                  onLogoutPress={() => setIsAccountRequested(true)}
                  user={user}
                />
              </ScrollView>
            </Animated.View>
          </Animated.View>

          <AccountOptions
            isLoggingOut={isLoggingOut}
            onClose={() => setIsAccountRequested(false)}
            onLogout={handleLogout}
            visible={isAccountOpen}
          />
        </View>
      </Modal>
    </>
  );
}

const styles = StyleSheet.create({
  // `Chat / Navbar Top` (NOTIF 40.01), igual nos frames de todos os módulos. Sem
  // `overflow: "hidden"`, que cortaria a sombra no iOS.
  collapsedHeader: {
    zIndex: 10,
    borderBottomLeftRadius: HEADER_RADIUS,
    borderBottomRightRadius: HEADER_RADIUS,
    backgroundColor: colors.palette.primary[900],
  },
  headerShadow: {
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 12 },
    shadowOpacity: 0.12,
    shadowRadius: 24,
    elevation: 8,
  },
  menuOverlay: {
    flex: 1,
  },
  expandingHeader: {
    overflow: "hidden",
    backgroundColor: colors.palette.primary[900],
  },
  headerTop: {
    paddingHorizontal: 30,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  brand: {
    minWidth: 0,
    flexShrink: 1,
    flexDirection: "row",
    alignItems: "center",
    gap: 15,
  },
  brandText: {
    minWidth: 0,
    flexShrink: 1,
  },
  brandName: {
    ...fontVariants.montserrat.bold,
    fontSize: 20,
    lineHeight: 24,
    color: colors.text.onBrand,
  },
  // No frame, as duas linhas se sobrepõem em 2.
  brandSubtitle: {
    ...fontVariants.montserrat.regular,
    marginTop: -2,
    fontSize: 13,
    lineHeight: 16,
    color: colors.text.onBrandMuted,
  },
  headerActions: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
  },
  roundButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.whiteSoft,
  },
  // `Fechar menu` (TAR 38.07): círculo de 42; a área de toque passa de 44.
  closeMenuButton: {
    width: 42,
    height: 42,
    borderRadius: 21,
  },
  buttonPressed: {
    opacity: 0.72,
    transform: [{ scale: 0.98 }],
  },
  expandedContent: {
    flex: 1,
  },
  expandedScrollContent: {
    flexGrow: 1,
    paddingHorizontal: 24,
    justifyContent: "space-between",
    // Quando o menu passa da tela e rola, o cartão da pessoa não encosta no último item.
    gap: 16,
  },
  // Tamanhos e cores dos frames TAR 37.07 e 38.07 (AJUSTE-015).
  menuContent: {
    paddingTop: 6,
    gap: 6,
  },
  menuItem: {
    minHeight: 56,
    borderRadius: 28,
    paddingHorizontal: 20,
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
  },
  menuItemActive: {
    backgroundColor: colors.overlay.menuSelected,
  },
  menuLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    flex: 1,
    color: colors.text.onBrand,
  },
  sectionArrow: {
    marginLeft: "auto",
  },
  submenu: {
    marginTop: 6,
    gap: 6,
  },
  // A seleção do submenu ocupa a largura inteira do menu, como no Figma;
  // o recuo fica no conteúdo.
  submenuItem: {
    minHeight: 48,
    borderRadius: 24,
    paddingLeft: 60,
    paddingRight: 20,
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
  },
  submenuItemActive: {
    backgroundColor: colors.overlay.menuSelected,
  },
  submenuLabel: {
    ...fontVariants.inter.medium,
    fontSize: 16,
    lineHeight: 23,
    flex: 1,
    color: colors.text.onBrandSubitem,
  },
  submenuLabelActive: {
    ...fontVariants.inter.semiBold,
    color: colors.text.onBrand,
  },
  // "Contador" da entrada de Minhas tarefas (TAR 37.07).
  submenuCounter: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 10,
    backgroundColor: colors.palette.red[700],
  },
  submenuCounterText: {
    ...fontVariants.inter.bold,
    fontSize: 11,
    lineHeight: 16,
    color: colors.text.onBrand,
  },
  // `Card — Usuário` (TAR 38.07): 84 de altura, com 16 de margem interna contando a borda.
  userCard: {
    minHeight: 84,
    borderRadius: 24,
    padding: 15,
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
    borderWidth: 1,
    borderColor: colors.border.onDarkSubtle,
    backgroundColor: colors.overlay.whiteFaint,
  },
  avatar: {
    width: 52,
    height: 52,
    borderRadius: 26,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.brand.accent,
  },
  avatarText: {
    ...fontVariants.inter.semiBold,
    fontSize: 20,
    lineHeight: 24,
    color: colors.text.onBrand,
  },
  onlineDot: {
    position: "absolute",
    right: -2,
    bottom: 0,
    width: 12,
    height: 12,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.border.onDark,
    backgroundColor: colors.status.online,
  },
  userText: {
    flex: 1,
    minWidth: 0,
  },
  userName: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  userDetail: {
    ...fontVariants.inter.regular,
    marginTop: 5,
    fontSize: 14,
    lineHeight: 17,
    color: colors.text.onBrandMuted,
  },
  logoutIconButton: {
    width: 42,
    height: 42,
    borderRadius: 21,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.whiteSoft,
  },
  modalOverlay: {
    flex: 1,
    padding: 24,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.scrim,
  },
  loadingOverlay: {
    backgroundColor: colors.overlay.loading,
  },
  modalCard: {
    width: "100%",
    maxWidth: 340,
    padding: 24,
    borderRadius: 24,
    backgroundColor: colors.surface.default,
  },
  modalTitle: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    marginBottom: 20,
    color: colors.text.heading,
    textAlign: "center",
  },
  logoutButton: {
    minHeight: 48,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.status.danger,
  },
  logoutButtonText: {
    ...typography.p,
    ...fontVariants.montserrat.semiBold,
    color: colors.text.onBrand,
  },
  closeModalButton: {
    minHeight: 48,
    marginTop: 10,
    borderRadius: 14,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.brand.primary,
  },
  closeModalButtonText: {
    ...typography.p,
    ...fontVariants.montserrat.semiBold,
    color: colors.brand.primary,
  },
});
