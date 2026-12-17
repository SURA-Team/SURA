// Textos da transferência de colaboradores (SPEC-018, PROP 18.01 a 18.24). Os
// nomes das propriedades entram sem artigo: "Sede Curitiba" e "Hotel Centro" não
// têm o mesmo gênero. Os motivos de recusa ficam em
// `collaborator-transfer-reasons.js`.

import { STOP_CAUSE } from "./collaborator-transfer-model";

const PENDING_NAME = "Cadastro pendente";
// Nomes escritos por extenso numa frase; os demais entram na quantidade.
const NAMES_IN_SENTENCE = 2;

export const OFFLINE_MESSAGE =
  "Sem internet. Quem você marcou continua marcado. Transferir volta quando a internet voltar.";

function collaborators(count) {
  return `${count} ${count === 1 ? "colaborador" : "colaboradores"}`;
}

/** Nome na lista; quem não fez o autocadastro ainda não tem (DEC-109, q4). */
export function collaboratorName({ name }) {
  return name || PENDING_NAME;
}

/** "Recepcionista · Recepção". O cargo pode faltar. */
export function collaboratorRole({ jobTitleName, sectorName }) {
  return [jobTitleName, sectorName].filter(Boolean).join(" · ");
}

/**
 * "Marina Souza e Carlos Lima" ou "Marina Souza, Carlos Lima e mais 3
 * colaboradores". Quem não tem nome entra só na quantidade.
 */
export function describeCollaborators(items) {
  const names = items
    .map(({ name }) => name)
    .filter(Boolean)
    .slice(0, NAMES_IN_SENTENCE);
  const others = items.length - names.length;

  if (names.length === 0) return collaborators(items.length);
  if (others > 0) return `${names.join(", ")} e mais ${collaborators(others)}`;

  return names.join(" e ");
}

/** Subtítulo da lista. Sem o nome ou o total ainda, fica só a orientação. */
export function listSubtitle(propertyName, total) {
  if (!propertyName || !total) return "Para inativar, transfira todos para outra propriedade.";

  const active = total === 1 ? "1 colaborador ativo" : `${total} colaboradores ativos`;
  return `${propertyName} tem ${active}. Para inativar, transfira todos para outra propriedade.`;
}

/** "2 de 12 selecionados". */
export function selectionSummary(selectedCount, total) {
  return `${selectedCount} de ${total} ${selectedCount === 1 ? "selecionado" : "selecionados"}`;
}

/** "Transferir (2)"; sem ninguém marcado, "Transferir". */
export function transferLabel(selectedCount) {
  return selectedCount > 0 ? `Transferir (${selectedCount})` : "Transferir";
}

/** "Mostrando 1–10 de 12 colaboradores"; na busca, "Mostrando 2 de 2 colaboradores". */
export function shownSummary(shownCount, totalItems, isSearch, [singular, plural]) {
  const shown = isSearch || shownCount <= 1 ? shownCount : `1–${shownCount}`;
  return `Mostrando ${shown} de ${totalItems} ${totalItems === 1 ? singular : plural}`;
}

/** Pop-up do PROP 18.18. */
export function confirmationTexts(items, destinationName) {
  const isSingle = items.length === 1;

  return {
    title: `Transferir ${collaborators(items.length)}?`,
    description: `${describeCollaborators(items)} ${isSingle ? "vai" : "vão"} para ${destinationName} agora, com o mesmo cargo e setor. Ninguém no destino precisa aprovar.`,
  };
}

/** Conclusão do PROP 18.20: só quando todos foram confirmados. */
export function completedTexts(items, destinationName) {
  const isSingle = items.length === 1;

  return {
    title: isSingle ? "Colaborador transferido" : "Colaboradores transferidos",
    description: isSingle
      ? `1 colaborador agora está em ${destinationName}. Onde trabalhava antes fica no histórico.`
      : `Os ${items.length} colaboradores agora estão em ${destinationName}. Onde trabalhavam antes fica no histórico.`,
  };
}

/**
 * Resultado parcial (PROP 18.21). Quem já está em outra propriedade, ou mudou,
 * também aparece como recusado: aí a tela não diz que todos continuam na origem.
 */
export function partialTexts({ transferredCount, originName, staysInOrigin }) {
  const transferred = `${collaborators(transferredCount)} ${
    transferredCount === 1 ? "foi transferido" : "foram transferidos"
  }.`;
  const origin = originName ? `em ${originName}` : "na propriedade";

  return {
    title: "Parte da transferência não foi feita",
    description: staysInOrigin ? `${transferred} Quem não foi continua ${origin}.` : transferred,
  };
}

const INTERRUPTED_DESCRIPTIONS = Object.freeze({
  [STOP_CAUSE.CONNECTION]:
    "A internet caiu no meio da transferência. Confira quem foi transferido antes de tentar novamente.",
  // Sem frame: o texto do excesso de pedidos já usado no app (recuperação de senha).
  [STOP_CAUSE.RATE_LIMITED]: "Aguarde alguns minutos e tente novamente.",
  // A sessão encerrada já levou o app ao login: nada a acrescentar ao título.
  [STOP_CAUSE.SESSION_ENDED]: "",
  [STOP_CAUSE.SERVICE]:
    "Serviço indisponível no momento. Confira quem foi transferido antes de tentar novamente em alguns instantes.",
});

/**
 * Lote interrompido (PROP 18.22). Na falha do serviço, e não da conexão, a causa
 * é a do PROP 18.09 (DEC-109, q3). A sessão encerrada e o 429 não têm frame.
 */
export function interruptedTexts(cause) {
  return {
    title: "A transferência foi interrompida",
    description: INTERRUPTED_DESCRIPTIONS[cause] ?? INTERRUPTED_DESCRIPTIONS[STOP_CAUSE.SERVICE],
  };
}

/**
 * Por que o colaborador não foi processado. De quem ficou sem resposta, não dá
 * para dizer que não foi transferido (D7): a nova tentativa confirma.
 */
export function notProcessedText({ unanswered }, cause) {
  if (unanswered) return "A resposta não chegou. Tente novamente para confirmar.";
  if (cause === STOP_CAUSE.CONNECTION) return "Não foi transferido: a internet caiu antes.";
  if (cause === STOP_CAUSE.SERVICE) return "Não foi transferido: o serviço ficou indisponível antes.";

  // Sessão encerrada ou 429: sem frame, só o começo do texto do PROP 18.22.
  return "Não foi transferido.";
}

/** Ninguém transferido (PROP 18.23). */
export function refusedTexts(total) {
  return {
    title: "Nenhum colaborador foi transferido",
    description:
      total === 1
        ? "O colaborador escolhido não pode ir para este destino. Nada mudou."
        : "Os colaboradores escolhidos não podem ir para este destino. Nada mudou.",
  };
}

/** "1 colaborador transferido.", de volta à lista (PROP 18.24). */
export function transferredNotice(count) {
  return `${collaborators(count)} ${count === 1 ? "transferido" : "transferidos"}.`;
}
