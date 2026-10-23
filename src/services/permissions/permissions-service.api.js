import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";

/**
 * Permissões efetivas do usuário autenticado, por `getCurrentUserPermissions`
 * (`GET /auth/me/permissions`, contrato de Autenticação e Acessos;
 * TASK-AUTH-040). O servidor obtém o usuário do access token: os papéis da
 * sessão (`{ roles }`) não são enviados nem usados.
 *
 * Devolve os códigos concedidos, sem repetir. Uma permissão condicional
 * (`scope`) entra pelo código, como a irrestrita: a avaliação do escopo na
 * interface está fora desta Task (PENDENTE na TASK-AUTH-040). O backend valida
 * toda permissão de novo (ADR-007, `RNF-SEG-04`).
 *
 * Falha da consulta (401 depois do tratamento de sessão do cliente HTTP, 403,
 * 503, rede) ou resposta sem a lista é rejeitada, para a tela mostrar o estado
 * de falha de carregamento: nenhuma permissão é concedida por omissão (*fail
 * closed*).
 *
 * @returns {Promise<string[]>}
 */
export async function getUserPermissions() {
  const data = await apiRequest("/auth/me/permissions", { authenticated: true });
  const permissions = data?.permissions;

  if (!Array.isArray(permissions)) {
    throw new ApiRequestError("A API devolveu uma lista de permissões inválida.", {
      status: 0,
      code: "INVALID_RESPONSE",
    });
  }

  const codes = permissions
    .map((permission) => permission?.code)
    .filter((code) => typeof code === "string" && code.length > 0);

  return [...new Set(codes)];
}
