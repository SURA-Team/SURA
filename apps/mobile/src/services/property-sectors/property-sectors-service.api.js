import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real das operações do setor na propriedade (SPEC-009, pesquisa
// D9), do contrato `estrutura-organizacional.openapi.yaml`: `getPropertySector`,
// `getPropertySectorManagers`, `replacePropertySectorManagers` e
// `listPropertyLinkedUsers` com `sectorId`. Os papéis do usuário não vão para o
// servidor: ele os deriva do access token.
//
// O `ETag` das três primeiras é a versão da lista de responsáveis do par
// propriedade e setor, e não a da propriedade (ADR-017).

function sectorPath(propertyId, sectorId) {
  return `/properties/${encodeURIComponent(propertyId)}/sectors/${encodeURIComponent(sectorId)}`;
}

/**
 * `getPropertySector`: `{ property, sector, managers, collaboratorsCount,
 * linkStatus, jobTitles, reference, etag }`. Sem resposta do Serviço de
 * Usuários, `collaboratorsCount` e `linkStatus` vêm nulos e os nomes ficam de
 * fora.
 */
export async function getPropertySector(propertyId, sectorId) {
  const { data, etag } = await apiRequest(sectorPath(propertyId, sectorId), {
    authenticated: true,
    withEtag: true,
  });

  return { ...data, etag };
}

/** `getPropertySectorManagers`: `{ propertyId, sectorId, managers, reference, etag }`. */
export async function getPropertySectorManagers(propertyId, sectorId) {
  const { data, etag } = await apiRequest(`${sectorPath(propertyId, sectorId)}/managers`, {
    authenticated: true,
    withEtag: true,
  });

  return { ...data, etag };
}

/**
 * `replacePropertySectorManagers`: envia sempre a lista completa pretendida,
 * `[{ userId, primary }]`, com `If-Match` (ADR-017). A lista vazia é válida e
 * devolve a referência ao principal da propriedade (RN-ORG-48).
 */
export async function replacePropertySectorManagers(
  propertyId,
  sectorId,
  { managers = [] } = {},
  { etag } = {},
) {
  const { data, etag: nextEtag } = await apiRequest(
    `${sectorPath(propertyId, sectorId)}/managers`,
    {
      method: "PUT",
      authenticated: true,
      body: {
        managers: managers.map(({ userId, primary }) => ({ userId, primary: Boolean(primary) })),
      },
      headers: etag ? { "If-Match": etag } : undefined,
      withEtag: true,
    },
  );

  return { ...data, etag: nextEtag };
}

/**
 * Colaboradores do setor na propriedade: `listPropertyLinkedUsers` com
 * `sectorId`, e `search` no nome, sem diferenciar maiúsculas e acentos. É a
 * lista de "Ver todos" e a busca da edição dos responsáveis.
 */
export async function listPropertySectorCollaborators(
  propertyId,
  sectorId,
  { page = 1, pageSize, search = "" } = {},
) {
  return apiRequest(
    `/properties/${encodeURIComponent(propertyId)}/linked-users${toQueryString({
      page,
      pageSize,
      sectorId,
      search: search.trim(),
    })}`,
    { authenticated: true },
  );
}
