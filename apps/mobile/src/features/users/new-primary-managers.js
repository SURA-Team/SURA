// Escolha do novo principal na inativação e na transferência de usuário
// (SPEC-013, T078; FR-013, research D12; PROP 13.24, 13.25 e 13.27).
//
// O aplicativo não sabe, antes do envio, de quais propriedades a pessoa é a
// principal. Envia sem `primaryManagers`; com o 409
// `USER_IS_PRIMARY_PROPERTY_MANAGER`, mostra um bloco "Novo principal da
// <propriedade>" para cada propriedade de `details.properties`, com os
// responsáveis que ficam, sem ninguém escolhido e com a mensagem de PROP 13.25.
// O reenvio leva `primaryManagers`. Quem decide é o servidor (constituição,
// VIII): aqui só se monta a escolha e se evita reenviar sem ela.

/**
 * Textos provisórios do bloco, no padrão das telas de responsáveis, para a
 * validação da UX/UI (os frames não estão no acervo como texto).
 */
export const NEW_PRIMARY_MESSAGES = Object.freeze({
  title: (propertyName) => `Novo principal da ${propertyName || "propriedade"}`,
  hint: "Escolha quem passa a ser a pessoa responsável principal.",
  required: "Escolha o novo responsável principal para continuar.",
  remainingTitle: "Responsáveis que ficam",
});

/**
 * Blocos de `details.properties` do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`:
 * `{ propertyId, propertyName, remainingManagers }`, com cada responsável que
 * fica em `{ id, name?, jobTitleName?, linkPropertyName? }`. Sem detalhes
 * aproveitáveis, a lista fica vazia.
 */
export function primaryBlocksFrom(error) {
  const properties = Array.isArray(error?.details?.properties) ? error.details.properties : [];

  return properties
    .filter((block) => block?.propertyId && Array.isArray(block.remainingManagers))
    .map((block) => ({
      propertyId: block.propertyId,
      propertyName: block.propertyName ?? "",
      remainingManagers: block.remainingManagers.filter((manager) => manager?.id),
    }));
}

/**
 * Mantém só as escolhas que ainda valem: a propriedade continua entre os
 * blocos e a pessoa escolhida continua entre os que ficam (o reenvio pode trazer
 * blocos novos).
 *
 * @param {{ [propertyId: string]: string }} choices
 */
export function keepValidChoices(blocks, choices) {
  return Object.fromEntries(
    Object.entries(choices ?? {}).filter(([propertyId, userId]) =>
      blocks.some(
        (block) =>
          block.propertyId === propertyId &&
          block.remainingManagers.some((manager) => manager.id === userId),
      ),
    ),
  );
}

/** Propriedades ainda sem o novo principal escolhido. */
export function missingPrimaryChoices(blocks, choices) {
  return blocks
    .filter((block) => !choices?.[block.propertyId])
    .map((block) => block.propertyId);
}

/** `primaryManagers` do reenvio, na ordem dos blocos. */
export function toPrimaryManagers(blocks, choices) {
  return blocks
    .filter((block) => choices?.[block.propertyId])
    .map((block) => ({ propertyId: block.propertyId, userId: choices[block.propertyId] }));
}

/**
 * Nomes das propriedades do 409 `USER_IS_LAST_PROPERTY_MANAGER`, de
 * `details.properties` (research D11). Sem eles, a lista fica vazia, e quem
 * chama usa o que tiver.
 */
export function lastManagerPropertyNames(error) {
  const properties = Array.isArray(error?.details?.properties) ? error.details.properties : [];

  return properties.map((property) => property?.propertyName).filter(Boolean);
}
