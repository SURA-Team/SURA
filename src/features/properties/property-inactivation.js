// Regras de interface da inativacao de propriedade.
//
// Nada aqui decide se a inativacao e permitida — isso e do servico, que recusa
// com `ApiRequestError`. Estas funcoes so evitam oferecer o que seria negado e
// traduzem a resposta para o usuario.

import { PROPERTY_STATUS } from "@/services/properties/properties-service";

/**
 * Forma do nome usada so para comparar: sem distincao entre maiusculas e
 * minusculas, sem espacos nas pontas e com qualquer sequencia de espacos entre
 * as palavras valendo como um so. A normalizacao NFC nao troca letra nenhuma —
 * so garante que um "é" digitado como letra unica e um "é" montado com acento
 * combinante contem como o mesmo caractere, ja que teclados diferentes
 * produzem um ou outro.
 */
function toComparableName(value) {
  return String(value ?? "")
    .normalize("NFC")
    .replace(/\s+/g, " ")
    .trim()
    .toLocaleLowerCase("pt-BR");
}

/**
 * Se o texto digitado confirma a inativacao.
 *
 * Como ao apagar um repositorio no GitHub, o nome precisa ser digitado por
 * inteiro — mas maiusculas, minusculas e espacos sobrando nao importam:
 * "SEDE CURITIBA", "sede curitiba " e "sede  curitiba" confirmam
 * "Sede Curitiba". Continuam contando as mesmas letras, com os mesmos acentos,
 * e o espaco que separa as palavras: "SedeCuritiba" nao confirma.
 */
export function matchesConfirmationName(typed, propertyName) {
  const expected = toComparableName(propertyName);

  // Um nome feito so de espacos nao pediria confirmacao de verdade.
  if (!expected) return false;

  return toComparableName(typed) === expected;
}

/**
 * De onde a tela de usuarios vinculados foi aberta. Ela e a mesma nos dois
 * casos; a origem so muda o que ela explica — vinda da inativacao, lembra por
 * que os usuarios precisam sair.
 */
export const LINKED_USERS_ORIGIN = Object.freeze({
  INACTIVATION: "inactivation",
});

/** Rota da tela de usuarios vinculados, com a origem quando houver. */
export function linkedUsersHref(propertyId, origin) {
  const path = `/properties/${propertyId}/linked-users`;

  return origin ? `${path}?origin=${encodeURIComponent(origin)}` : path;
}

/** Se ainda faz sentido oferecer "Inativar" para esta propriedade. */
export function canInactivateProperty(property) {
  return Boolean(property) && property.status !== PROPERTY_STATUS.INACTIVE;
}

/** Quantos usuarios ainda prendem a propriedade, segundo a copia da tela. */
export function countLinkedUsers(property) {
  return Math.max(0, Math.trunc(Number(property?.collaboratorsCount) || 0));
}

/** "1 colaborador vinculado" / "12 colaboradores vinculados" */
export function describeLinkedUsers(count) {
  return count === 1
    ? "1 colaborador vinculado"
    : `${count} colaboradores vinculados`;
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function digitsOf(value) {
  return String(value ?? "").replace(/\D/g, "");
}

/**
 * Se a busca e um pedaco de CPF: so digitos e a pontuacao do CPF. Assim "123",
 * "123.456" e "123.456.789-09" procuram no CPF, mas "joao1" continua sendo
 * texto — e numeros soltos no e-mail nao viram falso positivo de CPF.
 */
function isCpfQuery(query) {
  return /^[\d.\-\s]+$/.test(query) && digitsOf(query).length > 0;
}

/**
 * Colaboradores cujo nome, e-mail, setor ou CPF casam com a busca.
 *
 * Texto ignora caixa e acento. CPF compara so os digitos: com ou sem pontos e
 * traco, digitado inteiro ou pela metade. A lista vem inteira do servico, entao
 * filtrar aqui basta.
 */
export function filterLinkedUsers(users = [], query = "") {
  const normalizedQuery = normalizeSearchValue(query);
  if (!normalizedQuery) return users;

  if (isCpfQuery(normalizedQuery)) {
    const queryDigits = digitsOf(normalizedQuery);

    return users.filter((user) => digitsOf(user.cpf).includes(queryDigits));
  }

  return users.filter((user) =>
    [user.name, user.email, user.sector].some((value) =>
      normalizeSearchValue(value).includes(normalizedQuery),
    ),
  );
}

/**
 * Propriedades que podem receber os usuarios movidos, no formato do
 * `SelectField`: nem a propria, nem as inativas — o servico recusa as duas.
 */
export function buildMoveTargetOptions(properties = [], currentPropertyId) {
  return properties
    .filter(
      (property) =>
        property.id !== currentPropertyId &&
        property.status !== PROPERTY_STATUS.INACTIVE,
    )
    .map((property) => ({ label: property.name, value: property.id }))
    .sort((a, b) => a.label.localeCompare(b.label, "pt-BR"));
}

/**
 * Mensagem para uma recusa ao mover ou inativar usuarios vinculados.
 */
export function getUnlinkUsersErrorMessage(error) {
  switch (error?.code) {
    case "TARGET_PROPERTY_INACTIVE":
      return "A propriedade de destino está inativa. Escolha outra.";
    case "PROPERTY_USERS_UPDATE_FORBIDDEN":
      return "Seu perfil não tem permissão para desvincular colaboradores.";
    case "VALIDATION_ERROR":
      return error.message;
    default:
      return "Não foi possível concluir a operação. Tente novamente em alguns instantes.";
  }
}

/**
 * Mensagem para uma recusa da inativacao.
 *
 * `PROPERTY_HAS_LINKED_USERS` nao passa por aqui: a tela o trata abrindo o aviso
 * de usuarios vinculados, e nao como erro.
 */
export function getInactivationErrorMessage(error) {
  switch (error?.code) {
    case "PROPERTY_ALREADY_INACTIVE":
      return "Esta propriedade já está inativa.";
    case "PROPERTY_INACTIVATE_FORBIDDEN":
      return "Seu perfil não tem permissão para inativar propriedades.";
    case "PROPERTY_NOT_FOUND":
      return "Propriedade não encontrada. Ela pode ter sido removida.";
    default:
      return "Não foi possível inativar a propriedade. Tente novamente em alguns instantes.";
  }
}
