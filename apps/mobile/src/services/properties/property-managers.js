// Responsáveis da propriedade na leitura (SPEC-013, research D1; ADR-040).
//
// O contrato de Estrutura Organizacional traz `managers`, uma lista de
// `PropertyManager` (`id`, `name` opcional, `primary` e, quando há vínculo,
// `jobTitleName` e `linkPropertyName`; research D10). `managerId` e
// `managerName` continuam na resposta só como espelho obsoleto do principal: o
// aplicativo os lê apenas quando `managers` não vem, como fallback, e os tira do
// objeto para que nenhuma tela dependa deles. Na escrita, só vai `managers`.

function copyManager({ id, name, primary, jobTitleName, linkPropertyName }) {
  return {
    id,
    ...(name ? { name } : {}),
    primary: Boolean(primary),
    ...(jobTitleName ? { jobTitleName } : {}),
    ...(linkPropertyName ? { linkPropertyName } : {}),
  };
}

/**
 * Lista de responsáveis da propriedade, com o principal primeiro e os demais
 * na ordem em que vieram. Sem `managers`, usa `managerId` e `managerName` como
 * o principal. A propriedade inativa não tem responsáveis (RN-ORG-40).
 */
export function readPropertyManagers(property) {
  if (Array.isArray(property?.managers)) {
    const managers = property.managers.map(copyManager);

    return [
      ...managers.filter((manager) => manager.primary),
      ...managers.filter((manager) => !manager.primary),
    ];
  }

  if (property?.managerId) {
    return [copyManager({ id: property.managerId, name: property.managerName, primary: true })];
  }

  return [];
}

/**
 * A propriedade como as telas a leem: `managers` no lugar de `managerId` e
 * `managerName`, e sem `managers` quando não há responsável.
 */
export function withPropertyManagers(property) {
  if (!property) return property;

  const { managerId: _managerId, managerName: _managerName, managers: _managers, ...rest } = property;
  const managers = readPropertyManagers(property);

  return managers.length > 0 ? { ...rest, managers } : rest;
}
