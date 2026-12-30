import { Fragment, useMemo } from "react";
import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import NotificationBackButton from "@/features/notifications/components/NotificationBackButton";
import {
  groupNotificationsForCenter,
  notificationAccessibilityLabel,
  isWarningNotification,
  notificationIcon,
  notificationMeta,
} from "@/features/notifications/notification-list-model";
import { CENTER_STATUS } from "@/features/notifications/useNotificationCenter";
import { colors, fontVariants } from "@/theme";

export const NOTIFICATION_CENTER_TEXTS = Object.freeze({
  title: "Notificações",
  markAll: "Marcar todos como lidos",
  emptyTitle: "Nenhuma notificação",
  emptyDescription: "Os avisos de conversas, tarefas, arquivos e convites aparecem aqui.",
  errorTitle: "Não foi possível carregar as notificações",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar de novo",
  offline:
    "Sem conexão. Você está vendo as últimas notificações carregadas. Elas se atualizam quando a conexão voltar.",
  // Sem frame: textos propostos para a página seguinte.
  loadingMore: "Carregando mais notificações…",
  loadMoreFailed: "Não foi possível carregar mais notificações. Tentar de novo",
});

const SKELETON_ROWS = 5;

/** Linha do aviso (40.03): ícone, título, resumo, hora, módulo, autor e a marca de não lido. */
function NotificationRow({ notification, now, onOpen }) {
  const unread = !notification.isRead;
  const warning = isWarningNotification(notification);
  return (
    <Pressable
      accessibilityLabel={notificationAccessibilityLabel(notification, now)}
      accessibilityRole="button"
      onPress={() => onOpen?.(notification)}
      style={({ pressed }) => [styles.row, unread && styles.rowUnread, pressed && styles.pressed]}
      testID={`notification-row-${notification.id}`}
    >
      <View style={[styles.iconCircle, warning && styles.iconCircleWarning]}>
        <Icon
          color={warning ? colors.wireframe.stateWarningIcon : colors.palette.primary[600]}
          name={notificationIcon(notification)}
          size={20}
        />
      </View>
      <View style={styles.texts}>
        <Text style={[styles.rowTitle, unread && styles.rowTitleUnread]}>{notification.title}</Text>
        <Text style={styles.rowSummary}>{notification.summary}</Text>
        <Text style={styles.rowMeta}>{notificationMeta(notification, now)}</Text>
      </View>
      {unread ? <View style={styles.unreadDot} testID="notification-unread-dot" /> : null}
    </Pressable>
  );
}

/** Esqueleto do carregamento (40.05). */
function LoadingSkeleton() {
  return (
    <View
      accessibilityLabel="Carregando notificações"
      accessibilityRole="progressbar"
      accessibilityState={{ busy: true }}
      style={styles.skeletonWrapper}
      testID="notification-center-loading"
    >
      <View style={styles.skeletonGroupLabel} />
      <View style={styles.card}>
        {Array.from({ length: SKELETON_ROWS }, (_, index) => (
          <View key={index} style={styles.skeletonRow}>
            <View style={styles.skeletonCircle} />
            <View style={styles.skeletonLines}>
              <View style={[styles.skeletonLine, styles.skeletonTitle]} />
              <View style={styles.skeletonLine} />
              <View style={[styles.skeletonLine, styles.skeletonMeta]} />
            </View>
          </View>
        ))}
      </View>
    </View>
  );
}

/**
 * Central de notificações (NOTIF 40.03 a 40.07): "Voltar", o título, "Marcar
 * todos como lidos" e os avisos em grupos por dia. Recebe o estado de
 * `useNotificationCenter`.
 */
export default function NotificationList({
  status,
  items,
  groupId,
  hasUnread,
  hasMore,
  isLoadingMore,
  loadMoreFailed,
  onBack,
  onLoadMore,
  onMarkAll,
  onOpen,
  onRetry,
}) {
  const now = useMemo(() => new Date(), []);
  const groups = useMemo(
    () => groupNotificationsForCenter(items, { groupId, now }),
    [groupId, items, now],
  );
  const isEmpty = status === CENTER_STATUS.READY && items.length === 0;
  const showsList = status === CENTER_STATUS.READY || status === CENTER_STATUS.OFFLINE;
  // Ativo só com a lista atualizada e algum não lido; some na central vazia (40.04).
  const canMarkAll = status === CENTER_STATUS.READY && hasUnread;

  function renderHeader() {
    return (
      <View style={styles.header}>
        <NotificationBackButton onPress={onBack} />
        <View style={styles.titleRow}>
          <Text accessibilityRole="header" style={styles.title}>
            {NOTIFICATION_CENTER_TEXTS.title}
          </Text>
          {isEmpty ? null : (
            <Pressable
              accessibilityRole="button"
              accessibilityState={{ disabled: !canMarkAll }}
              disabled={!canMarkAll}
              hitSlop={8}
              onPress={onMarkAll}
              testID="notification-mark-all"
            >
              <Text style={[styles.markAll, !canMarkAll && styles.markAllDisabled]}>
                {NOTIFICATION_CENTER_TEXTS.markAll}
              </Text>
            </Pressable>
          )}
        </View>
        {status === CENTER_STATUS.OFFLINE ? (
          <OfflineBanner message={NOTIFICATION_CENTER_TEXTS.offline} />
        ) : null}
        {status === CENTER_STATUS.LOADING ? <LoadingSkeleton /> : null}
        {status === CENTER_STATUS.ERROR ? (
          <StateCard
            action={{ label: NOTIFICATION_CENTER_TEXTS.retry, onPress: onRetry }}
            description={NOTIFICATION_CENTER_TEXTS.errorDescription}
            icon="alert-circle"
            title={NOTIFICATION_CENTER_TEXTS.errorTitle}
            tone={STATE_CARD_TONES.WARNING}
            variant="frame"
          />
        ) : null}
        {isEmpty ? (
          <StateCard
            description={NOTIFICATION_CENTER_TEXTS.emptyDescription}
            icon="bell"
            title={NOTIFICATION_CENTER_TEXTS.emptyTitle}
            tone={STATE_CARD_TONES.BRAND}
            variant="frame"
          />
        ) : null}
      </View>
    );
  }

  function renderFooter() {
    if (isLoadingMore) {
      return (
        <View style={styles.footer}>
          <Loading accessibilityLabel={NOTIFICATION_CENTER_TEXTS.loadingMore} size={28} variant="spinner" />
        </View>
      );
    }
    if (loadMoreFailed && hasMore) {
      return (
        <Button
          buttonStyle={BUTTON_STYLES.OUTLINE}
          label={NOTIFICATION_CENTER_TEXTS.loadMoreFailed}
          onPress={onLoadMore}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.footerButton}
        />
      );
    }
    return null;
  }

  return (
    <FlatList
      ListFooterComponent={renderFooter()}
      ListHeaderComponent={renderHeader()}
      contentContainerStyle={styles.content}
      data={showsList ? groups : []}
      keyExtractor={(group) => group.key}
      onEndReached={hasMore && !loadMoreFailed ? onLoadMore : undefined}
      onEndReachedThreshold={0.4}
      renderItem={({ item: group }) => (
        <View style={styles.group} testID={group.isPushGroup ? "notification-push-group" : undefined}>
          <Text style={styles.groupLabel}>{group.label}</Text>
          <View style={styles.card}>
            {group.items.map((notification, index) => (
              <Fragment key={notification.id}>
                {index > 0 ? <View style={styles.divider} /> : null}
                <NotificationRow notification={notification} now={now} onOpen={onOpen} />
              </Fragment>
            ))}
          </View>
        </View>
      )}
      showsVerticalScrollIndicator={false}
      style={styles.list}
      testID="notification-center"
    />
  );
}

// Valores do NOTIF 40.03.
const styles = StyleSheet.create({
  list: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 24,
    gap: 16,
  },
  header: { gap: 16 },
  titleRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 24,
    lineHeight: 30,
    color: colors.palette.grey[900],
  },
  markAll: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.primary[600],
  },
  markAllDisabled: { color: colors.palette.grey[400] },
  group: { gap: 16 },
  groupLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 16,
    letterSpacing: 0.52,
    color: colors.palette.grey[600],
  },
  card: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  rowUnread: { backgroundColor: colors.wireframe.emptyPhotoSurface },
  pressed: { opacity: 0.72 },
  iconCircle: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  iconCircleWarning: { backgroundColor: colors.wireframe.stateWarningSurface },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  rowTitle: {
    ...fontVariants.inter.medium,
    fontSize: 15,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  rowTitleUnread: { ...fontVariants.inter.semiBold },
  rowSummary: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  rowMeta: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[500],
  },
  unreadDot: {
    width: 8,
    height: 8,
    marginTop: 6,
    borderRadius: 4,
    backgroundColor: colors.palette.primary[600],
  },
  footer: { alignItems: "center", paddingVertical: 8 },
  footerButton: { alignSelf: "center", borderRadius: 10 },
  skeletonWrapper: { gap: 16 },
  skeletonGroupLabel: {
    width: 44,
    height: 12,
    borderRadius: 6,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonRow: { flexDirection: "row", gap: 12, paddingHorizontal: 14, paddingVertical: 12 },
  skeletonCircle: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: colors.wireframe.skeletonStrong,
  },
  skeletonLines: { flex: 1, gap: 8, paddingTop: 2 },
  skeletonLine: { height: 10, borderRadius: 5, backgroundColor: colors.wireframe.skeletonStrong },
  skeletonTitle: { width: "70%" },
  skeletonMeta: { width: "35%" },
});
