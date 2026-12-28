import { router, useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import {
  UserDetailErrorState,
  UserDetailSkeleton,
  UserNotFoundState,
} from "@/features/users/components/UserDetailStates";
import UserDetails from "@/features/users/components/UserDetails";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { canInactivateUser } from "@/features/users/user-inactivation";
import { canTransferUser } from "@/features/users/user-transfer";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import useAuth from "@/hooks/useAuth";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS, isAdmin } from "@/services/permissions/permissions-service";
import { USER_STATUS, getUser } from "@/services/users/users-service";

export default function UserDetailsScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const {
    permissions,
    can,
    isLoading: isLoadingPermissions,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const canReactivate = permissions.includes(PERMISSIONS.USERS_REACTIVATE);
  const { user: currentUser } = useAuth();
  // A transferência é conferida com o vínculo do usuário como alvo: com escopo,
  // só dentro do alcance de quem transfere (SPEC-020, pesquisa D11).
  const transferAccessFor = (target) => ({
    canTransfer: can(PERMISSIONS.USERS_TRANSFER, {
      propertyId: target?.officialLink?.property?.id,
      sectorId: target?.officialLink?.sector?.id,
    }),
    canReadRoles: permissions.includes(PERMISSIONS.ROLES_READ),
    isAdmin: isAdmin(currentUser?.roles),
  });
  const leaveDetails = useBackTo("/users");

  // A cada foco: ao voltar da inativação ou da transferência, a tela mostra o
  // usuário atualizado.
  const { data: user, error, isLoading, reload } = useServiceLoad(
    useCallback(() => getUser(userId, context), [context, userId]),
    { onFocus: true },
  );

  function renderContent() {
    if (isLoading || isLoadingPermissions) {
      return <UserDetailSkeleton />;
    }

    // `USER_NOT_FOUND` e `FORBIDDEN` (fora do escopo) não se distinguem.
    if (error && !["USER_NOT_FOUND", "FORBIDDEN"].includes(error.code)) {
      return <UserDetailErrorState error={error} onRetry={reload} />;
    }

    if (error || !user) return <UserNotFoundState onBack={leaveDetails} />;

    // Sem as permissões, as ações sumiriam como se a pessoa não as tivesse: é
    // erro, e não falta de acesso (SPEC-020, FR-022).
    if (permissionsFailed) return <UserDetailErrorState onRetry={reloadPermissions} />;

    return (
      <UserDetails
        canInactivate={canInactivateUser(user, canInactivate)}
        canTransfer={canTransferUser(user, transferAccessFor(user))}
        onInactivate={() => router.push(`/users/${user.id}/inactivate`)}
        onReactivate={
          canReactivate && user.status === USER_STATUS.INACTIVE
            ? () => router.push(`/users/${user.id}/reactivate`)
            : undefined
        }
        onTransfer={() => router.push(`/users/${user.id}/transfer`)}
        user={user}
      />
    );
  }

  return (
    <UsersScreenFrame
      backLabel="Voltar para usuários"
      onBack={leaveDetails}
      revised
      subtitle="Veja os dados deste usuário."
      title="Detalhes do usuário"
    >
      {renderContent()}
    </UsersScreenFrame>
  );
}
