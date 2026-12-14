import { StyleSheet, Text, View } from "react-native";
import { UserStateBlock } from "@/features/users/components/LoadStates";
import { isNetworkFailure } from "@/services/http/network-failure";
import { colors, fontVariants } from "@/theme";

// Estados do detalhe do usuário (USR 15.40 a 15.43, SPEC-015).

const SKELETON_CARDS = [0, 1];
const SKELETON_LINES = [300, 240, 280];

/** Blocos em esqueleto, com "Carregando o usuário…" (USR 15.40). */
export function UserDetailSkeleton() {
  return (
    <View
      accessibilityLabel="Carregando o usuário…"
      accessibilityLiveRegion="polite"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.skeleton}
    >
      {SKELETON_CARDS.map((card) => (
        <View
          importantForAccessibility="no-hide-descendants"
          key={card}
          style={styles.skeletonCard}
        >
          <View style={styles.skeletonHeading}>
            <View style={styles.skeletonAvatar} />
            <View style={styles.skeletonTexts}>
              <View style={[styles.skeletonLine, { width: 200 }]} />
              <View style={styles.skeletonMeta} />
            </View>
          </View>
          {SKELETON_LINES.map((width) => (
            <View key={width} style={[styles.skeletonLine, { width }]} />
          ))}
        </View>
      ))}
      <Text style={styles.skeletonLabel}>Carregando o usuário…</Text>
    </View>
  );
}

/** O usuário não carregou: "Sem internet" (USR 15.43) ou a falha do sistema (USR 15.41). */
export function UserDetailErrorState({ error, onRetry }) {
  const action = { label: "Tentar novamente", onPress: onRetry };

  return isNetworkFailure(error) ? (
    <UserStateBlock
      action={action}
      description="Não foi possível carregar o usuário. Confira sua internet."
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
      title="Não foi possível carregar o usuário"
    />
  );
}

/**
 * Usuário inexistente ou fora do escopo (USR 15.42): a tela não distingue os
 * dois casos (ADR-007 e ADR-019).
 */
export function UserNotFoundState({ onBack }) {
  return (
    <UserStateBlock
      action={{ label: "Voltar para usuários", onPress: onBack }}
      description="Este usuário não existe ou você não tem acesso a ele."
      icon="search"
      title="Usuário não encontrado"
    />
  );
}

const styles = StyleSheet.create({
  skeletonCard: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  skeleton: { gap: 16 },
  skeletonHeading: { paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 12 },
  skeletonAvatar: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: colors.palette.grey[200],
  },
  skeletonTexts: { flex: 1, gap: 8 },
  skeletonLine: {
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
