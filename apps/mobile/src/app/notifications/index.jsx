import { router } from "expo-router";
import { useCallback } from "react";
import NotificationList from "@/features/notifications/components/NotificationList";
import useNotificationCenter from "@/features/notifications/useNotificationCenter";
import useHardwareBack from "@/hooks/useHardwareBack";

function goBack() {
  if (router.canGoBack()) router.back();
  else router.replace("/home");
}

/** Central de notificações (NOTIF 40.03 a 40.07; SPEC-040, história 2). */
export default function NotificationCenterScreen() {
  const navigate = useCallback((route) => {
    router.push(route);
  }, []);
  const center = useNotificationCenter({ navigate });

  useHardwareBack(
    useCallback(() => {
      goBack();
      return true;
    }, []),
  );

  return (
    <NotificationList
      hasMore={center.hasMore}
      hasUnread={center.hasUnread}
      isLoadingMore={center.isLoadingMore}
      items={center.items}
      loadMoreFailed={center.loadMoreFailed}
      onBack={goBack}
      onLoadMore={center.loadMore}
      onMarkAll={center.markAll}
      onOpen={center.open}
      onRetry={center.retry}
      status={center.status}
    />
  );
}
