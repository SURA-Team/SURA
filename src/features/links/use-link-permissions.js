import { useMemo } from "react";
import useAuth from "@/hooks/useAuth";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { linkPermissionsOf } from "./link-permissions";

/**
 * `useUserPermissionsState` para as telas de Vínculos: as permissões de perfis
 * só valem para o `admin` (`linkPermissionsOf`). A lista é memorizada, porque
 * as telas a usam nas dependências dos carregamentos.
 */
export default function useLinkPermissionsState() {
  const { user } = useAuth();
  const roles = user?.roles;
  const state = useUserPermissionsState();
  const permissions = useMemo(
    () => linkPermissionsOf(state.permissions, roles),
    [roles, state.permissions],
  );

  return { ...state, permissions };
}
