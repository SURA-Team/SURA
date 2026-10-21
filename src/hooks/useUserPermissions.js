import { useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

/**
 * Permissões da sessão e se elas ainda estão carregando.
 *
 * Telas que mostram um estado de "sem acesso" precisam distinguir "ainda não
 * sei" de "não tem": sem `isLoading`, o aviso piscaria antes de as permissões
 * chegarem.
 */
export function usePermissionsState() {
  const { user } = useAuth();
  const roles = user?.roles;
  // `roles` guarda para quais papéis a lista foi carregada: trocar de sessão
  // volta a "carregando" sem precisar limpar o estado dentro do efeito.
  const [state, setState] = useState({ permissions: [], roles: undefined, loaded: false });

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) setState({ permissions: nextPermissions, roles, loaded: true });
      })
      .catch(() => {
        if (isMounted) setState({ permissions: [], roles, loaded: true });
      });

    return () => {
      isMounted = false;
    };
  }, [roles]);

  return {
    permissions: state.permissions,
    isLoading: !state.loaded || state.roles !== roles,
  };
}

export default function useUserPermissions() {
  return usePermissionsState().permissions;
}
