import { useCallback, useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

const LOADING_STATE = Object.freeze({
  permissions: [],
  rolesKey: undefined,
  isLoaded: false,
  hasError: false,
});

/**
 * Os papéis pelo conteúdo, e não pela referência: a retomada da sessão traz um
 * `user` novo, lido do armazenamento, com os mesmos papéis. Sem a chave, a
 * lista seria consultada de novo e as telas recarregariam, perdendo o que a
 * pessoa estava editando.
 */
export function rolesKeyOf(roles) {
  return JSON.stringify(roles ?? null);
}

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
  const rolesKey = rolesKeyOf(user?.roles);
  // `rolesKey` guarda para quais papéis a lista foi carregada: trocar de sessão
  // volta a "carregando" sem precisar limpar o estado dentro do efeito.
  const [state, setState] = useState(LOADING_STATE);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let isMounted = true;
    const roles = JSON.parse(rolesKey) ?? undefined;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) {
          setState({ permissions: nextPermissions, rolesKey, isLoaded: true, hasError: false });
        }
      })
      .catch(() => {
        if (isMounted) setState({ permissions: [], rolesKey, isLoaded: true, hasError: true });
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, rolesKey]);

  const reload = useCallback(() => {
    setState(LOADING_STATE);
    setReloadKey((key) => key + 1);
  }, []);

  const isCurrent = state.rolesKey === rolesKey;

  return {
    permissions: isCurrent ? state.permissions : [],
    isLoaded: state.isLoaded && isCurrent,
    hasError: state.hasError && isCurrent,
    reload,
  };
}

/**
 * Permissões da sessão e se elas ainda estão carregando, para as telas que só
 * distinguem "ainda não sei" de "não tem".
 */
export function usePermissionsState() {
  const { permissions, isLoaded } = useUserPermissionsState();

  return { permissions, isLoading: !isLoaded };
}

export default function useUserPermissions() {
  return useUserPermissionsState().permissions;
}
