import { useCallback, useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

const LOADING_STATE = Object.freeze({ permissions: [], isLoaded: false, hasError: false });

/**
 * Permissões do usuário e se elas já chegaram.
 *
 * `isLoaded` separa "ainda carregando" de "sem permissão": sem ele, uma tela que
 * mostra o estado de acesso negado o exibiria por um instante a todos.
 * `hasError` separa "a consulta falhou" de "sem permissão": a falha pede o
 * estado de erro com nova tentativa (`reload`), e não o de acesso negado.
 */
export function useUserPermissionsState() {
  const { user } = useAuth();
  const roles = user?.roles;
  const [state, setState] = useState(LOADING_STATE);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) {
          setState({ permissions: nextPermissions, isLoaded: true, hasError: false });
        }
      })
      .catch(() => {
        if (isMounted) setState({ permissions: [], isLoaded: true, hasError: true });
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, roles]);

  const reload = useCallback(() => {
    setState(LOADING_STATE);
    setReloadKey((key) => key + 1);
  }, []);

  return { ...state, reload };
}

export default function useUserPermissions() {
  return useUserPermissionsState().permissions;
}
