// Textos das recusas da inativação e da transferência de quem é responsável da
// propriedade (SPEC-013, história 5; RN-USER-85 e RN-ORG-38). O servidor decide;
// aqui só se monta a mensagem a partir do 409.
//
// A escolha do novo principal fica no bloco "Novo principal" das telas (T078,
// `new-primary-managers.js`); a mensagem do principal abaixo só aparece quando o
// 409 não traz os responsáveis que ficam. Os textos do principal e da
// transferência são propostos: a seção 4.4 do Conteúdo e Mensagens de Usuários
// só tem o do último responsável na inativação.

/** "A", "A e B" ou "A, B e C". */
function joinNames(names) {
  if (names.length <= 1) return names[0] ?? "";

  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

/**
 * `USER_IS_LAST_PROPERTY_MANAGER`: a pessoa é a única responsável.
 *
 * @param {string} name nome de quem seria inativado ou transferido.
 * @param {string[]} propertyNames nomes das propriedades, quando conhecidos.
 * @param {string} verb "inativar" ou "transferir".
 */
export function describeLastManagerBlock(name, propertyNames, verb) {
  if (propertyNames.length > 1) {
    return `${name} é a última pessoa responsável ativa pelas propriedades ${joinNames(propertyNames)}. Defina outro responsável por cada uma antes de ${verb}.`;
  }

  const properties = propertyNames.length ? ` ${propertyNames[0]}` : "";

  return `${name} é a última pessoa responsável ativa pela propriedade${properties}. Defina outro responsável antes de ${verb}.`;
}

/**
 * `USER_IS_PRIMARY_PROPERTY_MANAGER`: a pessoa é a principal de propriedades
 * com outros responsáveis. Os nomes vêm de `details.properties[].propertyName`.
 *
 * @param {string} name nome de quem seria inativado ou transferido.
 * @param {{ propertyName?: string }[]} [properties] `details.properties`.
 * @param {string} verb "inativar" ou "transferir".
 */
export function describePrimaryManagerBlock(name, properties = [], verb) {
  const names = properties.map((property) => property?.propertyName).filter(Boolean);

  if (properties.length > 1) {
    const list = names.length ? ` ${joinNames(names)}` : "";

    return `${name} é a pessoa responsável principal pelas propriedades${list}, que têm outros responsáveis. Defina o novo responsável principal de cada uma antes de ${verb}.`;
  }

  const property = names.length ? ` ${names[0]}` : "";

  return `${name} é a pessoa responsável principal pela propriedade${property}, que tem outros responsáveis. Defina o novo responsável principal da propriedade antes de ${verb}.`;
}
