import { router } from "expo-router";
import { StyleSheet, Text, View } from "react-native";
import { BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import Icon from "@/components/ui/Icon";
import UserActionButton from "@/features/users/components/UserActionButton";
import UserListCard from "@/features/users/components/UserListCard";
import { isNetworkFailure } from "@/services/http/network-failure";
import { colors, fontVariants } from "@/theme";

/** Falha ao carregar, com "Tentar novamente". */
export function LoadErrorState({ title, onRetry }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Tentar novamente", onPress: onRetry }}
      alert
      description="Verifique sua conexão e tente novamente."
      iconName="wifi-off"
      title={title}
    />
  );
}

/**
 * Usuário inexistente ou fora do escopo: a tela não distingue os dois casos
 * (ADR-007 e ADR-019).
 */
export function UserUnavailableState({ onBack }) {
  return (
    <EmptyState
      action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Voltar para usuários", onPress: onBack }}
      alert
      description="Ele pode ter sido removido ou estar fora do seu escopo de acesso."
      iconName="search"
      title="Usuário não encontrado ou sem acesso"
    />
  );
}

/** Sem a permissão da área. */
export function NoAccessState({ title, description }) {
  return (
    <EmptyState
      action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
      description={description}
      iconName="lock"
      title={title}
    />
  );
}

// ——— Estados da lista de usuários (USR 15.10 a 15.13, 15.15 e 15.16) ———

/**
 * Bloco de um estado da lista e do detalhe (USR 15.41 a 15.43): ícone, título,
 * texto e uma ação.
 */
export function UserStateBlock({ icon, isWarning = false, title, description, action }) {
  return (
    <View accessibilityLiveRegion="polite" style={styles.block}>
      <View style={[styles.circle, isWarning && styles.circleWarning]}>
        <Icon
          color={isWarning ? colors.wireframe.stateWarningIcon : colors.palette.grey[500]}
          name={icon}
          size={32}
        />
      </View>
      <Text accessibilityRole="header" style={styles.title}>
        {title}
      </Text>
      {description ? <Text style={styles.description}>{description}</Text> : null}
      {action ? <UserActionButton compact label={action.label} onPress={action.onPress} /> : null}
    </View>
  );
}

const SKELETON_ROWS = [0, 1, 2, 3, 4, 5];

/** Cards em esqueleto, com "Carregando usuários…" (USR 15.10). */
export function UserListSkeleton() {
  return (
    <View
      accessibilityLabel="Carregando usuários…"
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.skeleton}
    >
      <UserListCard importantForAccessibility="no-hide-descendants">
        {SKELETON_ROWS.map((row) => (
          <View key={row} style={styles.skeletonRow}>
            <View style={styles.skeletonAvatar} />
            <View style={styles.skeletonTexts}>
              <View style={styles.skeletonName} />
              <View style={styles.skeletonMeta} />
            </View>
          </View>
        ))}
      </UserListCard>
      <Text style={styles.skeletonLabel}>Carregando usuários…</Text>
    </View>
  );
}

/** Nenhum usuário cadastrado (USR 15.11). Sem `onInvite`, só a mensagem. */
export function UserListEmptyState({ onInvite }) {
  return (
    <UserStateBlock
      action={onInvite ? { label: "Convidar colaborador", onPress: onInvite } : undefined}
      description={onInvite ? "Convide o primeiro colaborador para começar." : undefined}
      icon="users"
      title="Nenhum usuário cadastrado ainda"
    />
  );
}

/**
 * Nada encontrado com a busca ou os filtros (USR 15.12). Com busca, vale o
 * texto do frame, que é o da busca sem filtros. Só com filtros não há frame:
 * o texto fica sem a busca, como pedido à UX/UI.
 */
export function UserListNoResultsState({ search, onClear }) {
  const description = search
    ? `Não encontramos usuários com "${search}" nesses filtros`
    : "Não encontramos usuários nesses filtros";

  return (
    <UserStateBlock
      action={{ label: "Limpar busca", onPress: onClear }}
      description={`${description}.`}
      icon="search"
      title="Nenhum usuário encontrado"
    />
  );
}

/** A lista não carregou: "Sem internet" (USR 15.15) ou a falha do sistema (USR 15.13). */
export function UserListErrorState({ error, onRetry }) {
  const action = { label: "Tentar novamente", onPress: onRetry };

  return isNetworkFailure(error) ? (
    <UserStateBlock
      action={action}
      description="Não foi possível carregar os usuários. Confira sua internet."
      icon="wifi-off"
      isWarning
      title="Sem internet"
    />
  ) : (
    <UserStateBlock
      action={action}
      description="Confira sua internet e tente novamente."
      icon="alert-triangle"
      isWarning
      title="Não foi possível carregar os usuários"
    />
  );
}

/** Sem `users.users.read` (USR 15.16), sem citar o nome técnico da permissão. */
export function UserListNoAccessState() {
  return (
    <UserStateBlock
      action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
      description="Peça acesso a um administrador para ver os usuários."
      icon="lock"
      title="Você não tem acesso a esta área"
    />
  );
}

const styles = StyleSheet.create({
  block: {
    paddingHorizontal: 24,
    paddingVertical: 32,
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  circle: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.palette.grey[100],
  },
  circleWarning: { backgroundColor: colors.wireframe.stateWarningSurface },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
    textAlign: "center",
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  skeleton: { gap: 16 },
  skeletonRow: { paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 12 },
  skeletonAvatar: {
    width: 40,
    height: 40,
    borderRadius: 10,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonName: {
    width: 200,
    maxWidth: "100%",
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonMeta: {
    width: 130,
    maxWidth: "100%",
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.wireframe.skeletonLineSoft,
  },
  skeletonLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
});
