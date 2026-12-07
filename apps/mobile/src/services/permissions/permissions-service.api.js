import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";

/**
 * Concessões efetivas do usuário autenticado, por `getCurrentUserPermissions`
 * (`GET /auth/me/permissions`, contrato de Autenticação e Acessos;
 * TASK-AUTH-040). O servidor obtém o usuário do access token: os papéis da
 * sessão (`{ roles }`) não são enviados nem usados.
 *
 * Devolve `{ code, scope? }`, sem repetir o par; `scope` só existe na concessão
 * com escopo (SPEC-020, pesquisa D11). A interface usa o escopo só para não
 * oferecer a ação: o backend valida toda permissão de novo (ADR-007,
 * `RNF-SEG-04`).
 *
 * Falha da consulta (401 depois do tratamento de sessão do cliente HTTP, 403,
 * 503, rede) ou resposta sem a lista é rejeitada, para a tela mostrar o estado
 * de falha de carregamento: nenhuma permissão é concedida por omissão (*fail
 * closed*).
 *
 * @returns {Promise<{ code: string, scope?: string }[]>}
 */
export async function getUserGrants() {
  const data = await apiRequest("/auth/me/permissions", { authenticated: true });
  const permissions = data?.permissions;

  if (!Array.isArray(permissions)) {
    throw new ApiRequestError("A API devolveu uma lista de permissões inválida.", {
      status: 0,
      code: "INVALID_RESPONSE",
    });
  }

  const grants = new Map();
  for (const permission of permissions) {
    const code = permission?.code;
    if (typeof code !== "string" || code.length === 0) continue;

    const scope =
      typeof permission?.scope === "string" && permission.scope.length > 0
        ? permission.scope
        : undefined;
    const key = `${code}|${scope ?? ""}`;
    if (!grants.has(key)) grants.set(key, scope ? { code, scope } : { code });
  }

  return [...grants.values()];
}

/**
 * Códigos concedidos, sem repetir, com ou sem escopo. Mantido para quem só
 * precisa saber se a permissão existe; a regra de escopo da interface fica em
 * `useUserPermissionsState` (`can`).
 *
 * @returns {Promise<string[]>}
 */
export async function getUserPermissions() {
  const grants = await getUserGrants();

  return [...new Set(grants.map((grant) => grant.code))];
}
