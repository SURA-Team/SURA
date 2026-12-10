import { useMemo } from "react";
import useAuth from "@/hooks/useAuth";
import { rolesKeyOf, useUserPermissionsState } from "@/hooks/useUserPermissions";
import { isAdmin } from "@/services/permissions/permissions-service";
import { linkPermissionsOf } from "./link-permissions";

/**
 * `useUserPermissionsState` para as telas de Vínculos: as permissões de perfis
 * só valem para o `admin` (`linkPermissionsOf`).
 *
 * A lista e o `serviceContext` (`{ roles }`, segundo argumento dos serviços)
 * dependem do conteúdo dos papéis, e não da referência do `user`: a retomada
 * da sessão traz um `user` novo, e as seleções não podem recarregar e perder o
 * que a pessoa estava editando (revisão do sura-app#39).
 *
 * `sessionPermissions` são as permissões da sessão, sem o filtro de Vínculos:
 * os botões que abrem cadastros fora de Vínculos as usam, como o de cargo
 * (`canCreateJobTitle`, D13 da SPEC-008).
 */
export default function useLinkPermissionsState() {
  const { user } = useAuth();
  const rolesKey = rolesKeyOf(user?.roles);
  const state = useUserPermissionsState();
  const serviceContext = useMemo(
    () => ({ roles: JSON.parse(rolesKey) ?? undefined }),
    [rolesKey],
  );
  const admin = isAdmin(serviceContext.roles);
  const permissions = useMemo(
    () => linkPermissionsOf(state.permissions, admin ? ["admin"] : []),
    [admin, state.permissions],
  );

  return { ...state, permissions, sessionPermissions: state.permissions, serviceContext };
}
