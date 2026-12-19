// Busca do usuário inativo a quem pertence o e-mail recusado no convite, para o
// botão "Reativar usuário" do USR 15.30 (SPEC-016, research D9). O 409 não traz
// o identificador, e a busca não revela nada novo: só recebe o `email` no item
// quem tem `users.personalData.read` (ADR-055).

import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { normalizeEmail } from "@/services/users/user-input";
import { USER_STATUS, listUsers } from "@/services/users/users-service";

const LOOKUP_PAGE_SIZE = 10;

/** Se a permissão foi concedida sem escopo. */
function hasUnscoped(grants, code) {
  return grants.some((grant) => grant.code === code && !grant.scope);
}

/**
 * Id do usuário inativo com exatamente este e-mail, ou `null`: sem as
 * permissões, sem um item igual ou com a busca em falha, o aviso fica sem o
 * botão. Nunca rejeita.
 *
 * @param {string} email como digitado.
 * @param {{ grants: { code: string, scope?: string }[], context: object }} session
 */
export async function findInactiveUserId(email, { grants, context }) {
  if (
    !hasUnscoped(grants, PERMISSIONS.USERS_REACTIVATE) ||
    !hasUnscoped(grants, PERMISSIONS.USERS_READ)
  ) {
    return null;
  }

  const wanted = normalizeEmail(email);

  try {
    const { items } = await listUsers(
      {
        search: wanted,
        pageSize: LOOKUP_PAGE_SIZE,
        filters: { status: USER_STATUS.INACTIVE },
      },
      context,
    );

    return items.find((user) => user.email && normalizeEmail(user.email) === wanted)?.id ?? null;
  } catch {
    return null;
  }
}
