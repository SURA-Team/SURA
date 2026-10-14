import { useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

/**
 * Permissões do usuário e se elas já chegaram.
 *
 * `isLoaded` separa "ainda carregando" de "sem permissão": sem ele, uma tela que
 * mostra o estado de acesso negado o exibiria por um instante a todos.
 */
export function useUserPermissionsState() {
  const { user } = useAuth();
  const roles = user?.roles;
  const [state, setState] = useState({ permissions: [], isLoaded: false });

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) setState({ permissions: nextPermissions, isLoaded: true });
      })
      .catch(() => {
        if (isMounted) setState({ permissions: [], isLoaded: true });
      });

    return () => {
      isMounted = false;
    };
  }, [roles]);

  return state;
}

export default function useUserPermissions() {
  return useUserPermissionsState().permissions;
}
