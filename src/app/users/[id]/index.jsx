import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import SkeletonList from "@/components/ui/SkeletonList";
import { LoadErrorState, UserUnavailableState } from "@/features/users/components/LoadStates";
import UserDetails from "@/features/users/components/UserDetails";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { canInactivateUser } from "@/features/users/user-inactivation";
import { canTransferUser } from "@/features/users/user-transfer";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import useAuth from "@/hooks/useAuth";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUser } from "@/services/users/users-service";

export default function UserDetailsScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const { user: currentUser } = useAuth();
  const transferAccess = {
    canTransfer: permissions.includes(PERMISSIONS.USERS_TRANSFER),
    canReadRoles: permissions.includes(PERMISSIONS.ROLES_READ),
    isAdmin: Boolean(currentUser?.roles?.includes("admin")),
  };
  const leaveDetails = useBackTo("/users");

  // A cada foco: ao voltar da inativação ou da transferência, a tela mostra o
  // usuário atualizado.
  const { data: user, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getUser(userId, context), [context, userId]),
    { onFocus: true },
  );

  function renderContent() {
    if (isLoading || isLoadingPermissions) {
      return <SkeletonList count={2} label="Carregando usuário…" lines={4} />;
    }

    // `USER_NOT_FOUND` e `FORBIDDEN` (fora do escopo) não se distinguem.
    if (error && !["USER_NOT_FOUND", "FORBIDDEN"].includes(error.code)) {
      return <LoadErrorState onRetry={reload} title="Não foi possível carregar o usuário" />;
    }

    if (error || !user) return <UserUnavailableState onBack={leaveDetails} />;

    return (
      <UserDetails
        canInactivate={canInactivateUser(user, canInactivate)}
        canTransfer={canTransferUser(user, transferAccess)}
        onInactivate={() => router.push(`/users/${user.id}/inactivate`)}
        onTransfer={() => router.push(`/users/${user.id}/transfer`)}
        user={user}
      />
    );
  }

  return (
    <UsersScreenFrame
      backLabel="Voltar para usuários"
      onBack={leaveDetails}
      subtitle="Dados cadastrais do usuário."
      title="Detalhes do usuário"
    >
      {renderContent()}
    </UsersScreenFrame>
  );
}
