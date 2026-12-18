// Textos das retiradas bloqueadas de Vínculos: setores do tipo de propriedade
// (VINC 08.20) e cargos do setor (VINC 08.41), com os textos dos frames (D16
// da pesquisa da SPEC-008). Saíram de `features/properties/` porque só Vínculos
// edita os setores do tipo (FR-019 da SPEC-008). Sem estado e sem chamadas: a
// tela usa estas funções e os testes as exercitam direto.
//
// Convites pendentes não impedem a retirada (TASK-DOC-066): as linhas mostram
// só as pessoas ativas, e a nota fixa diz que os convites serão cancelados,
// sem a quantidade e sem dizer que quem enviou será avisado (DEC-033 q4).

import { countLabel } from "./link-messages";

/** "Recepção", "Recepção e Copa", "Recepção, Copa e Governança". */
function joinNames(names) {
  if (names.length <= 1) return names[0] ?? "";

  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

// Quantas propriedades o pop-up do bloqueio nomeia; as demais viram "e mais N".
// Decisão de Eduardo Kipper de 2026-10-20, para o pop-up não crescer com o
// tipo: as Mensagens (seção 4.5) pedem a lista, sem fixar o tamanho.
export const BLOCKED_PROPERTIES_PREVIEW = 3;

export const BLOCKED_INVITATIONS_NOTE =
  "Convites pendentes não impedem: eles serão cancelados ao retirar.";

/**
 * `SECTOR_HAS_LINKED_USERS` (VINC 08.20): `{ title, description, items, more }`,
 * com uma linha por propriedade que impediu a retirada (nome e "N pessoas") e,
 * além das três primeiras, `more` com "E mais N propriedades.".
 */
export function describeBlockedRemoval(details) {
  const sectors = Array.isArray(details?.sectors) ? details.sectors : [];
  const names = sectors.map((sector) => sector.name).filter(Boolean);
  const several = names.length > 1;
  const subject = joinNames(names) || "O setor";

  const properties = new Map();
  sectors.forEach((sector) =>
    (sector.properties ?? []).forEach((property) => {
      const known = properties.get(property.id) ?? {
        id: property.id,
        name: property.name,
        linkedUsersCount: 0,
      };
      known.linkedUsersCount += property.linkedUsersCount ?? 0;
      properties.set(property.id, known);
    }),
  );

  const blocking = [...properties.values()].filter((property) => property.linkedUsersCount > 0);
  const rest = blocking.length - BLOCKED_PROPERTIES_PREVIEW;

  return {
    title: several ? "Não é possível retirar os setores" : "Não é possível retirar o setor",
    description: `${subject} ${several ? "têm" : "tem"} pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar ${several ? "os setores" : "o setor"}. Nada foi alterado.`,
    items: blocking.slice(0, BLOCKED_PROPERTIES_PREVIEW).map((property) => ({
      key: property.id,
      title: property.name,
      detail: countLabel(property.linkedUsersCount, "pessoa", "pessoas"),
    })),
    more: rest > 0 ? `E mais ${countLabel(rest, "propriedade", "propriedades")}.` : null,
  };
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

// VINC 08.11: salvar sem nenhum setor marcado.
export const EMPTY_SELECTION_MESSAGE = "Marque pelo menos um setor para salvar.";

/**
 * `JOB_TITLE_HAS_LINKED_USERS` na retirada de cargo do setor (VINC 08.41), a
 * partir de `details.jobTitles`: `{ title, description, items }`, com uma
 * linha por cargo (nome e "N pessoas ativas").
 */
export function describeBlockedJobTitles(details, sectorName) {
  const jobTitles = Array.isArray(details?.jobTitles) ? details.jobTitles : [];
  const several = jobTitles.length > 1;
  const where = sectorName ? `no setor ${sectorName}` : "neste setor";

  return {
    title: several ? "Não é possível retirar os cargos" : "Não é possível retirar o cargo",
    description: `Estes cargos têm pessoas ativas ${where}. Transfira as pessoas antes de retirar. Nada foi alterado.`,
    items: jobTitles.map((jobTitle) => ({
      key: jobTitle.id ?? jobTitle.name,
      title: jobTitle.name,
      detail:
        jobTitle.linkedUsersCount > 0
          ? countLabel(jobTitle.linkedUsersCount, "pessoa ativa", "pessoas ativas")
          : null,
    })),
    more: null,
  };
}
