// Textos da alteração dos setores do tipo de propriedade (seção 5.6 da
// especificação de UX/UI de Estrutura Organizacional, seção 4.5 das Mensagens e
// ADR-017), usados em Vínculos → Propriedades (TASK-ORG-018). Sem estado e sem
// chamadas: a tela usa estas funções e os testes as exercitam direto.

/** "Recepção", "Recepção e Copa", "Recepção, Copa e Governança". */
function joinNames(names) {
  if (names.length <= 1) return names[0] ?? "";

  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

function countLabel(count, singular, plural) {
  return `${count} ${count === 1 ? singular : plural}`;
}

// Quantas propriedades o pop-up do bloqueio nomeia; as demais viram "e mais N".
// Decisão de Eduardo Kipper de 2026-10-20, para o pop-up não crescer com o
// tipo: as Mensagens (seção 4.5) pedem a lista, sem fixar o tamanho.
export const BLOCKED_PROPERTIES_PREVIEW = 3;

/** "(4 usuários ativos e 1 convite pendente)", sem as contagens zeradas. */
function blockingCountsOf(property) {
  const parts = [];

  if (property.linkedUsersCount > 0) {
    parts.push(countLabel(property.linkedUsersCount, "usuário ativo", "usuários ativos"));
  }
  if (property.pendingInvitationsCount > 0) {
    parts.push(countLabel(property.pendingInvitationsCount, "convite pendente", "convites pendentes"));
  }

  return parts.length > 0 ? ` (${parts.join(" e ")})` : "";
}

/**
 * `SECTOR_HAS_LINKED_USERS` (PROP 06.2 e seção 4.5 das Mensagens): mensagem com
 * os setores e a lista das propriedades que impediram a retirada, a partir de
 * `details.sectors`.
 */
export function describeBlockedRemoval(details, typeLabel) {
  const sectors = Array.isArray(details?.sectors) ? details.sectors : [];
  const names = sectors.map((sector) => sector.name).filter(Boolean);
  const subject = joinNames(names) || "O setor";
  const verb = names.length > 1 ? "têm" : "tem";
  const message = `${subject} ${verb} usuários ativos ou convites pendentes em propriedades do tipo ${typeLabel}. Resolva esses vínculos antes de remover o setor do tipo.`;

  const properties = new Map();
  sectors.forEach((sector) =>
    (sector.properties ?? []).forEach((property) => {
      const known = properties.get(property.id) ?? {
        name: property.name,
        linkedUsersCount: 0,
        pendingInvitationsCount: 0,
      };
      known.linkedUsersCount += property.linkedUsersCount ?? 0;
      known.pendingInvitationsCount += property.pendingInvitationsCount ?? 0;
      properties.set(property.id, known);
    }),
  );

  if (properties.size === 0) return message;

  const all = [...properties.values()];
  const named = all
    .slice(0, BLOCKED_PROPERTIES_PREVIEW)
    .map((property) => `${property.name}${blockingCountsOf(property)}`);
  const rest = all.length - named.length;
  const list =
    rest > 0
      ? `${named.join(", ")} e mais ${countLabel(rest, "propriedade", "propriedades")}`
      : joinNames(named);

  return `${message}\n\nPropriedades que impediram a retirada: ${list}.`;
}

/** Aviso na tela para as recusas que não têm pop-up (seção 4.5 das Mensagens). */
export function typeSectorsErrorMessage(error) {
  if (error?.code === "VALIDATION_ERROR" || error?.status === 400) {
    return "Um dos setores selecionados não existe mais. Nenhuma alteração foi feita. Atualize a lista e tente de novo.";
  }

  if (error?.code === "FORBIDDEN" || error?.status === 403) {
    return "Você não tem permissão para um dos setores selecionados. Nenhuma alteração foi feita.";
  }

  return "Não foi possível salvar os setores do tipo. Tente novamente em instantes.";
}

export const EMPTY_SELECTION_MESSAGE = "Selecione ao menos um setor para o tipo.";
