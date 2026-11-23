import { useCallback, useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

const LOADING_STATE = Object.freeze({
  permissions: [],
  sessionKey: undefined,
  isLoaded: false,
  hasError: false,
});

// Sem sessão (por exemplo, logo depois do logout), nenhuma permissão: nada é
// consultado, para não chamar `GET /auth/me/permissions` sem token e disparar a
// recuperação de sessão do HTTP 401 (TASK-AUTH-040).
const SIGNED_OUT_STATE = Object.freeze({
  permissions: [],
  isLoaded: true,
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
 * Chave da lista carregada: o usuário e os papéis, pelo conteúdo. Com os mocks
 * desligados, as permissões efetivas são do usuário do token, e não só dos
 * papéis (TASK-AUTH-040): outro usuário com os mesmos papéis consulta de novo.
 * Sem `user`, `null`.
 */
function sessionKeyOf(user) {
  if (!user) return null;
  return JSON.stringify([user.id ?? null, user.roles ?? null]);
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
  const sessionKey = sessionKeyOf(user);
  // `sessionKey` guarda para qual sessão a lista foi carregada: trocar de
  // sessão volta a "carregando" sem precisar limpar o estado dentro do efeito.
  const [state, setState] = useState(LOADING_STATE);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    if (sessionKey === null) return undefined;

    let isMounted = true;
    const [, roles] = JSON.parse(sessionKey);

    getUserPermissions({ roles: roles ?? undefined })
      .then((nextPermissions) => {
        if (isMounted) {
          setState({ permissions: nextPermissions, sessionKey, isLoaded: true, hasError: false });
        }
      })
      .catch(() => {
        if (isMounted) setState({ permissions: [], sessionKey, isLoaded: true, hasError: true });
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, sessionKey]);

  const reload = useCallback(() => {
    setState(LOADING_STATE);
    setReloadKey((key) => key + 1);
  }, []);

  if (sessionKey === null) return { ...SIGNED_OUT_STATE, reload };

  const isCurrent = state.sessionKey === sessionKey;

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
