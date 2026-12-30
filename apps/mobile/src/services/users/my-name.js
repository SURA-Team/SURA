import { getMyProfile } from "./users-service";

// O nome de quem entrou, para o menu e para "Eu (lembrete)". A sessão não o traz: ele vem
// do perfil que `resolveAccessStage` lê ao abrir o app. Fica só na memória, preso ao id da
// pessoa: o nome de uma conta não aparece em outra no mesmo aparelho.

const names = new Map();
// Quem já teve a consulta de reserva nesta sessão, mesmo que ela tenha falhado.
const requested = new Set();
const listeners = new Set();

function notify() {
  for (const listener of listeners) listener();
}

/** Avisa quando o nome muda; devolve a função que para de avisar. */
export function subscribeToMyName(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** O nome de `userId`, ou `null` enquanto não se sabe. */
export function myNameOf(userId) {
  return names.get(userId) ?? null;
}

/** Guarda o nome do perfil lido. Antes do fim do autocadastro, o perfil não tem nome. */
export function rememberMyName(profile) {
  const name = profile?.name?.trim();
  if (!profile?.id || !name) return;
  names.set(profile.id, name);
  notify();
}

/** Recomeça a cada acesso (`resolveAccessStage`). */
export function forgetMyName() {
  names.clear();
  requested.clear();
  notify();
}

/**
 * Consulta o perfil uma vez, quando o nome não veio na abertura: depois do autocadastro ou
 * se aquela leitura falhou. Se falhar de novo, as telas seguem sem o nome até o próximo
 * acesso.
 */
export async function requestMyName({ userId, email }) {
  if (!userId || names.has(userId) || requested.has(userId)) return;
  requested.add(userId);

  try {
    rememberMyName(await getMyProfile({ userId, email }));
  } catch {
    // O nome só enfeita: quem usa tem um texto de reserva.
  }
}
