import { useCallback, useEffect, useMemo, useState } from "react";
import useAuth from "./useAuth";
import { getUserGrants } from "../services/permissions/permissions-service";
import { getMyProfile } from "../services/users/users-service";

const NO_GRANTS = Object.freeze([]);

const LOADING_STATE = Object.freeze({
  grants: NO_GRANTS,
  link: null,
  sessionKey: undefined,
  isLoaded: false,
  hasError: false,
});

// Escopos que a interface sabe avaliar. Nenhuma permissão aceita hoje `self`,
// `team` ou `managementChain` (ADR-007): concedidos por engano, não valem.
const PROPERTY_SCOPE = "property";
const SECTOR_SCOPE = "sector";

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
  return JSON.stringify([user.id ?? null, user.roles ?? null, user.email ?? null]);
}

/** `{ propertyId, sectorId }` do `officialLink` do `User`; sem vínculo, `null`. */
function linkOf(profile) {
  const link = profile?.officialLink;
  if (!link?.property?.id || !link?.sector?.id) return null;

  return { propertyId: link.property.id, sectorId: link.sector.id };
}

/**
 * Se a concessão alcança o alvo (SPEC-020, pesquisa D11; DEC-016, q6).
 *
 * - sem escopo: sempre;
 * - com escopo e sem o vínculo da própria pessoa (sem vínculo ou leitura que
 *   falhou): nunca, com ou sem alvo;
 * - com escopo e sem alvo: sim, porque o servidor limita o resultado (por
 *   exemplo, "Convidar colaborador");
 * - com escopo e com alvo: `property` exige a propriedade do vínculo; `sector`,
 *   o par propriedade e setor dele (ADR-007).
 */
export function grantCovers(grant, link, target) {
  if (!grant.scope) return true;
  if (!link) return false;
  if (!target) return grant.scope === PROPERTY_SCOPE || grant.scope === SECTOR_SCOPE;
  if (!target.propertyId || target.propertyId !== link.propertyId) return false;
  if (grant.scope === PROPERTY_SCOPE) return true;
  if (grant.scope === SECTOR_SCOPE) return target.sectorId === link.sectorId;

  return false;
}

/**
 * Permissões do usuário e se elas já chegaram.
 *
 * `isLoaded` separa "ainda carregando" de "sem permissão": sem ele, uma tela que
 * mostra o estado de acesso negado o exibiria por um instante a todos.
 * `hasError` separa "a consulta falhou" de "sem permissão": a falha pede o
 * estado de erro com nova tentativa (`reload`), e não o de acesso negado.
 *
 * As concessões vêm com o escopo (`grants`). O vínculo da própria pessoa
 * (`GET /users/me`) só é lido quando alguma concessão tem escopo. Se essa
 * leitura falhar, as concessões com escopo não valem para nenhuma ação, as sem
 * escopo continuam valendo e `hasError` fica verdadeiro, para a tela mostrar o
 * estado de erro (DEC-016, q6). `permissions` traz só os códigos que valem sem
 * alvo, e `can(code, alvo)` confere uma ação sobre uma propriedade ou um setor.
 * `link` é o vínculo lido, `{ propertyId, sectorId }`, ou `null` quando não há
 * concessão com escopo, não há vínculo ou a leitura falhou.
 *
 * `reload` volta a "carregando"; `refresh` consulta de novo sem mexer no que está na tela,
 * e, se falhar, continua valendo a última resposta boa.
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
    const [userId, roles, email] = JSON.parse(sessionKey);
    const context = { roles: roles ?? undefined, userId: userId ?? undefined, email };

    async function load() {
      const grants = await getUserGrants({ roles: context.roles });
      if (!grants.some((grant) => grant.scope)) return { grants, link: null, hasError: false };

      try {
        return { grants, link: linkOf(await getMyProfile(context)), hasError: false };
      } catch {
        return { grants, link: null, hasError: true };
      }
    }

    load()
      .catch(() => ({ grants: NO_GRANTS, link: null, hasError: true }))
      .then((loaded) => {
        if (!isMounted) return;
        setState((current) => {
          const hasGoodAnswer = current.sessionKey === sessionKey && !current.hasError;
          return loaded.hasError && hasGoodAnswer
            ? current
            : { ...loaded, sessionKey, isLoaded: true };
        });
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, sessionKey]);

  const refresh = useCallback(() => setReloadKey((key) => key + 1), []);
  const reload = useCallback(() => {
    setState(LOADING_STATE);
    refresh();
  }, [refresh]);

  const isCurrent = sessionKey !== null && state.sessionKey === sessionKey;
  const grants = isCurrent ? state.grants : NO_GRANTS;
  const link = isCurrent ? state.link : null;

  const can = useCallback(
    (code, target) =>
      grants.some((grant) => grant.code === code && grantCovers(grant, link, target)),
    [grants, link],
  );
  const permissions = useMemo(
    () => [...new Set(grants.map((grant) => grant.code))].filter((code) => can(code)),
    [can, grants],
  );

  if (sessionKey === null) {
    return {
      permissions: NO_GRANTS,
      grants: NO_GRANTS,
      link: null,
      can,
      isLoaded: true,
      hasError: false,
      reload,
      refresh,
    };
  }

  return {
    permissions,
    grants,
    link,
    can,
    isLoaded: state.isLoaded && isCurrent,
    hasError: state.hasError && isCurrent,
    reload,
    refresh,
  };
}

/**
 * Permissões da sessão e se elas ainda estão carregando, para as telas que só
 * distinguem "ainda não sei" de "não tem". `hasError` e `reload` servem às
 * telas que mostram o estado de erro da consulta (FR-022).
 */
export function usePermissionsState() {
  const { permissions, can, isLoaded, hasError, reload } = useUserPermissionsState();

  return { permissions, can, isLoading: !isLoaded, hasError, reload };
}

/**
 * Só os códigos que valem sem alvo. Quem fica montado o tempo todo, como o menu do app, diz
 * em `isVisible` quando aparece: a cada vez, a lista é consultada de novo.
 *
 * @param {{ isVisible?: boolean }} [options]
 */
export default function useUserPermissions({ isVisible = false } = {}) {
  const { permissions, refresh } = useUserPermissionsState();

  useEffect(() => {
    if (isVisible) refresh();
  }, [isVisible, refresh]);

  return permissions;
}
