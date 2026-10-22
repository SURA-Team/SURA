import { LinearGradient } from "expo-linear-gradient";
import { router, usePathname } from "expo-router";
import { useMemo, useState } from "react";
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
import useUserPermissions from "@/hooks/useUserPermissions";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import Logo from "@/components/ui/Logo";
import { colors, fontVariants, typography } from "@/theme";

const HEADER_ELEMENT_HEIGHT = 52;
const HEADER_VERTICAL_GAP = 26;
const HEADER_CONTENT_HEIGHT =
  HEADER_ELEMENT_HEIGHT + HEADER_VERTICAL_GAP * 2;

// Inclua novas telas aqui somente quando a respectiva rota for implementada.
const AVAILABLE_SCREENS = [
  { key: "home", label: "Tela Inicial", icon: "home", path: "/home" },
  {
    key: "structures",
    label: "Estruturas",
    icon: "structure",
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
        icon: "sector",
        path: "/sectors",
        permission: "structures.sectors.read",
      },
      {
        key: "job-titles",
        label: "Cargos",
        icon: "sector",
        path: "/job-titles",
        permission: "structures.jobTitles.read",
      },
    ],
  },
  // Aparece com qualquer uma das leituras dos tipos de vínculo (seção 6 da
  // Matriz de permissões; VINC 01). `users.roles.read` fica de fora: os perfis
  // em Vínculos são só do `admin` (`features/links/link-permissions.js`).
  {
    key: "links",
    label: "Vínculos",
    icon: "link",
    path: "/links",
    anyPermission: ["structures.sectors.read", "structures.jobTitles.read"],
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
    icon: "file",
    path: "/files",
    permission: "files.files.read",
  },
];

/** A seção abre expandida quando contém a tela atual. */
function isInsideSection(screen, pathname) {
  return Boolean(
    screen.children?.some((child) => pathname.startsWith(child.path)),
  );
}

function Brand({ compact = false }) {
  return (
    <View style={[styles.brand, compact && styles.compactBrand]}>
      <Logo
        background
        backgroundColor={colors.surface.brandMark}
        backgroundRadius={16}
        iconColor={colors.brand.accent}
        iconSize={compact ? 30 : 34}
        size={compact ? 44 : 52}
      />
      <View>
        <Text style={[styles.brandName, compact && styles.compactBrandName]}>S.U.R.A.</Text>
        <Text style={[styles.brandSubtitle, compact && styles.compactBrandSubtitle]}>Rede Andrade</Text>
      </View>
    </View>
  );
}

function RoundButton({ icon, label, onPress, compact = false, badge = false }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      accessibilityState={{ disabled: !onPress }}
      aria-disabled={!onPress}
      disabled={!onPress}
      hitSlop={8}
      onPress={onPress}
      style={({ pressed }) => [
        styles.roundButton,
        compact && styles.compactRoundButton,
        pressed && styles.buttonPressed,
      ]}
    >
      <Icon name={icon} size={compact ? 20 : 24} color={colors.text.onBrand} />
      {badge ? <View style={styles.notificationDot} /> : null}
    </Pressable>
  );
}

function UserCard({ user, onPress }) {
  const name = user?.name || user?.fullName || "Usuário";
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
    <Pressable
      accessibilityHint="Abre as opções da conta"
      accessibilityLabel={`Opções de ${name}`}
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [
        styles.userCard,
        pressed && styles.buttonPressed,
      ]}
    >
      <View style={styles.avatar}>
        <Text style={styles.avatarText}>{initials}</Text>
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
    </Pressable>
  );
}

function AccountModal({ visible, onClose, onLogout, isLoggingOut }) {
  return (
    <Modal
      animationType="fade"
      onRequestClose={isLoggingOut ? () => {} : onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <View
        style={[styles.modalOverlay, isLoggingOut && styles.loadingOverlay]}
      >
        {isLoggingOut ? (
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
      </View>
    </Modal>
  );
}

export default function AppHeader({ user, permissions, onLogout, showDashboardActions = false }) {
  const pathname = usePathname();
  const requestedPermissions = useUserPermissions();
  const effectivePermissions = permissions ?? requestedPermissions;
  const { height: screenHeight, width: screenWidth } = useWindowDimensions();
  const compact = showDashboardActions && screenWidth < 400;
  const insets = useSafeAreaInsets();
  const usesEdgeToEdgeInsets = insets.top > 0;
  const verticalGap = showDashboardActions ? 22 : HEADER_VERTICAL_GAP;
  const collapsedHeight = insets.top + (showDashboardActions ? 96 : HEADER_CONTENT_HEIGHT);
  const headerTopLayoutStyle = {
    height: collapsedHeight,
    paddingTop: insets.top + verticalGap,
    paddingBottom: verticalGap,
  };
  const [expansion] = useState(() => new Animated.Value(0));
  const [isMenuVisible, setIsMenuVisible] = useState(false);
  const [isAccountModalVisible, setIsAccountModalVisible] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [overlayHeight, setOverlayHeight] = useState(screenHeight);
  const [expandedSections, setExpandedSections] = useState(() =>
    Object.fromEntries(
      AVAILABLE_SCREENS.filter((screen) => screen.children).map((screen) => [
        screen.key,
        isInsideSection(screen, pathname),
      ]),
    ),
  );

  const visibleScreens = useMemo(
    () =>
      AVAILABLE_SCREENS.map((screen) => ({
        ...screen,
        children: screen.children?.filter(
          (child) =>
            !child.permission ||
            effectivePermissions.includes(child.permission),
        ),
      })).filter(
        (screen) =>
          (!screen.permission || effectivePermissions.includes(screen.permission)) &&
          (!screen.anyPermission ||
            screen.anyPermission.some((permission) => effectivePermissions.includes(permission))) &&
          (!screen.children || screen.children.length > 0),
      ),
    [effectivePermissions],
  );

  function toggleSection(key) {
    setExpandedSections((current) => ({ ...current, [key]: !current[key] }));
  }

  function navigateTo(path) {
    closeMenu();
    if (path !== pathname) router.replace(path);
  }

  function openMenu() {
    expansion.stopAnimation();
    expansion.setValue(0);
    setIsMenuVisible(true);

    requestAnimationFrame(() => {
      Animated.timing(expansion, {
        toValue: 1,
        duration: 320,
        useNativeDriver: false,
      }).start();
    });
  }

  function closeMenu() {
    expansion.stopAnimation();
    Animated.timing(expansion, {
      toValue: 0,
      duration: 260,
      useNativeDriver: false,
    }).start(({ finished }) => {
      if (finished) setIsMenuVisible(false);
    });
  }

  const animatedHeight = expansion.interpolate({
    inputRange: [0, 1],
    outputRange: [collapsedHeight, overlayHeight],
  });
  const animatedRadius = expansion.interpolate({
    inputRange: [0, 1],
    outputRange: [24, 0],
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
      setIsAccountModalVisible(false);
      closeMenu();
    } finally {
      setIsLoggingOut(false);
    }
  }

  return (
    <>
      <View style={[styles.collapsedHeader, showDashboardActions && styles.dashboardHeader, { height: collapsedHeight }]}>
        <LinearGradient
          colors={showDashboardActions ? [colors.brand.deep, colors.brand.deep, colors.brand.deep] : colors.gradients.header.colors}
          locations={colors.gradients.header.locations}
          style={StyleSheet.absoluteFill}
        />

        <View
          style={[styles.headerTop, headerTopLayoutStyle]}
        >
          <Brand compact={compact} />
          <View style={styles.headerActions}>
            {showDashboardActions ? (
              <>
                <RoundButton compact={compact} icon="search" label="Buscar (em breve)" />
                <RoundButton compact={compact} badge icon="bell" label="Notificações (em breve)" />
              </>
            ) : null}
            <RoundButton compact={compact} icon="menu" label="Abrir menu" onPress={openMenu} />
          </View>
        </View>
      </View>

      <Modal
        animationType="none"
        navigationBarTranslucent={usesEdgeToEdgeInsets && insets.bottom > 0}
        onRequestClose={closeMenu}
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
            style={[
              styles.expandingHeader,
              {
                height: animatedHeight,
                borderBottomLeftRadius: animatedRadius,
                borderBottomRightRadius: animatedRadius,
              },
            ]}
          >
            <LinearGradient
              colors={colors.gradients.header.colors}
              locations={colors.gradients.header.locations}
              style={StyleSheet.absoluteFill}
            />

            <View
              style={[styles.headerTop, headerTopLayoutStyle]}
            >
              <Brand compact={compact} />
              <RoundButton
                compact={compact}
                icon="close"
                label="Fechar menu"
                onPress={closeMenu}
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
                  { paddingBottom: Math.max(20, insets.bottom + 12) },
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
                              name={isExpanded ? "arrow-up" : "arrow-down"}
                              size={18}
                              style={styles.sectionArrow}
                            />
                          )}
                        </Pressable>

                        {hasChildren && isExpanded && (
                          <View style={styles.submenu}>
                            {screen.children.map((child) => {
                              const isChildActive = pathname.startsWith(child.path);
                              return (
                                <Pressable
                                  accessibilityRole="button"
                                  accessibilityState={{
                                    selected: isChildActive,
                                  }}
                                  key={child.key}
                                  onPress={() => navigateTo(child.path)}
                                  style={({ pressed }) => [
                                    styles.submenuItem,
                                    isChildActive && styles.menuItemActive,
                                    pressed && styles.buttonPressed,
                                  ]}
                                >
                                  <Icon
                                    name={child.icon}
                                    size={18}
                                    color={colors.text.onBrandSoft}
                                  />
                                  <Text style={styles.submenuLabel}>
                                    {child.label}
                                  </Text>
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
                  onPress={() => setIsAccountModalVisible(true)}
                  user={user}
                />
              </ScrollView>
            </Animated.View>
          </Animated.View>
        </View>
      </Modal>

      <AccountModal
        isLoggingOut={isLoggingOut}
        onClose={() => setIsAccountModalVisible(false)}
        onLogout={handleLogout}
        visible={isAccountModalVisible}
      />
    </>
  );
}

const styles = StyleSheet.create({
  collapsedHeader: {
    zIndex: 10,
    overflow: "hidden",
    borderBottomLeftRadius: 24,
    borderBottomRightRadius: 24,
  },
  dashboardHeader: {
    borderBottomLeftRadius: 8,
    borderBottomRightRadius: 8,
  },
  menuOverlay: {
    flex: 1,
  },
  expandingHeader: {
    overflow: "hidden",
  },
  headerTop: {
    paddingHorizontal: 16,
    paddingBottom: HEADER_VERTICAL_GAP,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  brand: {
    minWidth: 0,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  compactBrand: { gap: 8 },
  compactBrandName: { fontSize: 18, lineHeight: 22 },
  compactBrandSubtitle: { fontSize: 10, lineHeight: 14 },
  headerActions: { flexDirection: "row", alignItems: "center", gap: 8 },
  compactRoundButton: { width: 40, height: 40 },
  notificationDot: {
    position: "absolute",
    top: 9,
    right: 10,
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: colors.status.danger,
  },
  brandName: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    color: colors.text.onBrand,
  },
  brandSubtitle: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.text.onBrandMuted,
  },
  roundButton: {
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.whiteSoft,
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
    paddingHorizontal: 20,
    justifyContent: "space-between",
  },
  menuContent: {
    paddingTop: 8,
  },
  menuItem: {
    minHeight: 46,
    borderRadius: 23,
    paddingHorizontal: 16,
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
  },
  menuItemActive: {
    borderWidth: 1,
    borderColor: colors.border.onDarkStrong,
    backgroundColor: colors.overlay.brandActive,
  },
  menuLabel: {
    ...typography.p,
    ...fontVariants.montserrat.semiBold,
    flex: 1,
    color: colors.text.onBrand,
  },
  sectionArrow: {
    marginLeft: "auto",
  },
  submenu: {
    marginBottom: 2,
  },
  submenuItem: {
    minHeight: 43,
    marginLeft: 18,
    borderRadius: 22,
    paddingHorizontal: 16,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  submenuLabel: {
    ...typography.small,
    ...fontVariants.montserrat.semiBold,
    color: colors.text.onBrand,
  },
  userCard: {
    minHeight: 66,
    borderRadius: 18,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.onDarkSubtle,
    backgroundColor: colors.overlay.whiteSoft,
  },
  avatar: {
    width: 42,
    height: 42,
    borderRadius: 21,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.brand.accent,
  },
  avatarText: {
    ...typography.p,
    ...fontVariants.montserrat.bold,
    color: colors.text.onBrand,
  },
  onlineDot: {
    position: "absolute",
    right: 0,
    bottom: 0,
    width: 10,
    height: 10,
    borderRadius: 5,
    borderWidth: 2,
    borderColor: colors.border.onDark,
    backgroundColor: colors.status.online,
  },
  userText: {
    flex: 1,
    minWidth: 0,
  },
  userName: {
    ...typography.small,
    ...fontVariants.montserrat.semiBold,
    color: colors.text.onBrand,
  },
  userDetail: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    marginTop: 2,
    color: colors.text.onBrandDim,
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
