// Regras de interface da inativacao de propriedade.
//
// Nada aqui decide se a inativacao e permitida — isso e do servico, que recusa
// com `ApiRequestError`. Estas funcoes so evitam oferecer o que seria negado e
// traduzem a resposta para o usuario.

import { PROPERTY_STATUS } from "@/services/properties/properties-service";

/**
 * Se o texto digitado confirma a inativacao.
 *
 * Como ao apagar um repositorio no GitHub: o nome precisa ser digitado igual,
 * com as mesmas maiusculas e acentos. So os espacos das pontas sao ignorados —
 * um espaco a mais colado pelo teclado nao e hesitacao de ninguem.
 */
export function matchesConfirmationName(typed, propertyName) {
  const expected = String(propertyName ?? "").trim();

  return expected.length > 0 && String(typed ?? "").trim() === expected;
}

/** Se ainda faz sentido oferecer "Inativar" para esta propriedade. */
export function canInactivateProperty(property) {
  return Boolean(property) && property.status !== PROPERTY_STATUS.INACTIVE;
}

/** Quantos usuarios ainda prendem a propriedade, segundo a copia da tela. */
export function countLinkedUsers(property) {
  return Math.max(0, Math.trunc(Number(property?.collaboratorsCount) || 0));
}

/** "1 usuário vinculado" / "12 usuários vinculados" */
export function describeLinkedUsers(count) {
  return count === 1 ? "1 usuário vinculado" : `${count} usuários vinculados`;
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
