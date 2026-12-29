import { forgetMyName, rememberMyName } from "../users/my-name";
import { getMyProfile } from "../users/users-service";
import { USER_STATUS } from "../users/user-status";

// Etapa do acesso depois do login (FEAT-AUTH-009 e FEAT-USER-013). Enquanto
// não for `READY`, o aplicativo fica bloqueado na tela da etapa.
export const ACCESS_STAGE = Object.freeze({
  READY: "ready",
  // Sessão aberta com a senha temporária: só a troca de senha é aceita.
  PASSWORD_CHANGE: "password-change",
  // Senha trocada e autocadastro ainda não concluído.
  REGISTRATION: "registration",
});

const ENTRY_ROUTES = Object.freeze({
  [ACCESS_STAGE.READY]: "/home",
  [ACCESS_STAGE.PASSWORD_CHANGE]: "/first-access/password",
  [ACCESS_STAGE.REGISTRATION]: "/first-access/registration",
});

/** Rota que a etapa abre. */
export function entryRouteFor(stage) {
  return ENTRY_ROUTES[stage] ?? ENTRY_ROUTES[ACCESS_STAGE.READY];
}

// Perfil lido por `resolveAccessStage`, entregue uma vez a quem confere a foto
// recusada (SPEC-017, US6), para não repetir a consulta na abertura.
let openingProfile = null;

/** O perfil da última abertura, uma vez só; depois, `null`. */
export function takeOpeningProfile() {
  const profile = openingProfile;
  openingProfile = null;
  return profile;
}

/**
 * Etapa de uma sessão recém-aberta. A troca de senha vem da própria sessão;
 * o autocadastro pendente, do perfil (`getMyProfile`), que também é o que o
 * próximo acesso consulta quando o app fechou no meio do cadastro.
 *
 * Se o perfil não puder ser consultado, o acesso segue liberado: o servidor
 * continua recusando o que a situação do usuário não permite.
 */
export async function resolveAccessStage(session) {
  openingProfile = null;
  forgetMyName();
  if (session?.passwordChangeRequired) return ACCESS_STAGE.PASSWORD_CHANGE;

  try {
    const profile = await getMyProfile({
      userId: session?.user?.id,
      email: session?.user?.email,
    });
    openingProfile = profile ?? null;
    rememberMyName(profile);

    return profile?.status === USER_STATUS.REGISTRATION_PENDING
      ? ACCESS_STAGE.REGISTRATION
      : ACCESS_STAGE.READY;
  } catch {
    return ACCESS_STAGE.READY;
  }
}
