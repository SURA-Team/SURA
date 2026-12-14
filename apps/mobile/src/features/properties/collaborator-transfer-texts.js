// Textos da transferência de colaboradores (SPEC-018, PROP 18.01 a 18.20). Os
// nomes das propriedades entram sem artigo: "Sede Curitiba" e "Hotel Centro" não
// têm o mesmo gênero.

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
 * Lote que não terminou com todos transferidos. Enquanto a história 3 não traz
 * quem ficou e o motivo (PROP 18.21 a 18.23), a tela diz quantos foram
 * confirmados e manda conferir a lista, sem afirmar o que não sabe.
 */
export function incompleteTexts({ transferredCount, total, originName, isInterrupted }) {
  const transferred = `${transferredCount} de ${collaborators(total)} ${
    transferredCount === 1 ? "foi transferido" : "foram transferidos"
  }.`;
  const check = `Confira na lista quem continua ${originName ? `em ${originName}` : "na propriedade"}`;

  if (isInterrupted) {
    return {
      title: "A transferência foi interrompida",
      description:
        transferredCount > 0
          ? `${transferred} ${check} antes de tentar novamente.`
          : `Nenhuma transferência foi confirmada. ${check} antes de tentar novamente.`,
    };
  }
  if (transferredCount === 0) {
    return { title: "Nenhum colaborador foi transferido", description: `${check}.` };
  }

  return { title: "Parte da transferência não foi feita", description: `${transferred} ${check}.` };
}
