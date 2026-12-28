import { PERMISSIONS } from "@/services/permissions/permissions-service";

/**
 * O que o formulário do convite trava, pelas concessões de
 * `users.invitations.create` e pelo vínculo da própria pessoa (SPEC-015,
 * research D6). As concessões se somam: vale a mais ampla.
 *
 * É só a resposta rápida da tela: o servidor recusa o que estiver fora do
 * escopo.
 *
 * @param {{ code: string, scope?: string }[]} grants concessões da sessão.
 * @param {{ propertyId: string, sectorId: string } | null} link vínculo próprio.
 * @param {{ propertyId?: string, sectorId?: string }} [optionsScope] escopo que
 *   veio com as opções do convite; preenchido, prevalece.
 * @returns {{ propertyId?: string, sectorId?: string } | null} `{}` sem nada
 *   travado, ou `null` quando nenhuma concessão vale.
 */
export function resolveInvitationScope(grants, link, optionsScope) {
  if (optionsScope?.propertyId || optionsScope?.sectorId) return optionsScope;

  const scopes = grants
    .filter((grant) => grant.code === PERMISSIONS.USERS_INVITATIONS_CREATE)
    .map((grant) => grant.scope);

  if (scopes.some((scope) => !scope)) return {};
  if (!link) return null;
  if (scopes.includes("property")) return { propertyId: link.propertyId };
  if (scopes.includes("sector")) return { propertyId: link.propertyId, sectorId: link.sectorId };

  return null;
}
