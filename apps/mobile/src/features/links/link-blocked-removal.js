// Textos das retiradas bloqueadas de Vínculos: setores do tipo de propriedade
// (VINC 12.1; seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional) e
// cargos do setor (VINC 12.2; seção 5.1 do Conteúdo e Mensagens — Vínculos).
// Saíram de `features/properties/` porque só Vínculos edita os setores do tipo
// (FR-019 da SPEC-008). Sem estado e sem chamadas: a tela usa estas funções e
// os testes as exercitam direto.
//
// Convites pendentes não impedem a retirada (TASK-DOC-066): a contagem mostrada
// é só a de usuários ativos ou de ocupantes, e os convites que seriam
// cancelados aparecem num complemento, só quando
// `details.effects.pendingInvitationsCount` é maior que zero. O complemento não
// diz que quem enviou o convite será avisado enquanto o aviso não existir
// (SPEC-028), pela DEC-033 q4, de 2026-12-04.

import { countLabel } from "./link-messages";

/** "Recepção", "Recepção e Copa", "Recepção, Copa e Governança". */
function joinNames(names) {
  if (names.length <= 1) return names[0] ?? "";

  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

/** Total dos convites pendentes que a operação cancelaria (`details.effects`). */
function pendingInvitationsOf(details) {
  const count = Number(details?.effects?.pendingInvitationsCount);

  return Number.isFinite(count) && count > 0 ? count : 0;
}

// Quantas propriedades o pop-up do bloqueio nomeia; as demais viram "e mais N".
// Decisão de Eduardo Kipper de 2026-10-20, para o pop-up não crescer com o
// tipo: as Mensagens (seção 4.5) pedem a lista, sem fixar o tamanho.
export const BLOCKED_PROPERTIES_PREVIEW = 3;

export const BLOCKED_SECTOR_REMOVAL_TITLE = "Não é possível remover";

/** Complemento dos convites na retirada de setor do tipo, ou "" sem convites. */
function sectorInvitationsNote(count, typeLabel) {
  if (count === 0) return "";
  if (count === 1) return "Ao remover o setor do tipo, 1 convite pendente será cancelado.";

  return `Ao remover o setor do tipo, ${count} convites pendentes nas propriedades do tipo ${typeLabel} serão cancelados.`;
}

/**
 * `SECTOR_HAS_LINKED_USERS` (VINC 12.1): mensagem com os setores, a lista das
 * propriedades que impediram a retirada, cada uma com os usuários ativos, e o
 * complemento dos convites, a partir de `details`.
 */
export function describeBlockedRemoval(details, typeLabel) {
  const sectors = Array.isArray(details?.sectors) ? details.sectors : [];
  const names = sectors.map((sector) => sector.name).filter(Boolean);
  const subject = joinNames(names) || "O setor";
  const verb = names.length > 1 ? "têm" : "tem";
  const parts = [
    `${subject} ${verb} usuários ativos em propriedades do tipo ${typeLabel}. Transfira ou inative esses usuários antes de remover o setor do tipo.`,
  ];

  const properties = new Map();
  sectors.forEach((sector) =>
    (sector.properties ?? []).forEach((property) => {
      const known = properties.get(property.id) ?? { name: property.name, linkedUsersCount: 0 };
      known.linkedUsersCount += property.linkedUsersCount ?? 0;
      properties.set(property.id, known);
    }),
  );

  const blocking = [...properties.values()].filter((property) => property.linkedUsersCount > 0);
  if (blocking.length > 0) {
    const named = blocking
      .slice(0, BLOCKED_PROPERTIES_PREVIEW)
      .map(
        (property) =>
          `${property.name} (${countLabel(property.linkedUsersCount, "usuário ativo", "usuários ativos")})`,
      );
    const rest = blocking.length - named.length;
    const list =
      rest > 0
        ? `${named.join(", ")} e mais ${countLabel(rest, "propriedade", "propriedades")}`
        : joinNames(named);

    parts.push(`Propriedades que impediram a retirada: ${list}.`);
  }

  const note = sectorInvitationsNote(pendingInvitationsOf(details), typeLabel);
  if (note) parts.push(note);

  return parts.join("\n\n");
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

/** "6 ocupantes", ou "" quando o cargo veio sem a contagem. */
function occupantsOf(jobTitle) {
  return jobTitle.linkedUsersCount > 0
    ? countLabel(jobTitle.linkedUsersCount, "ocupante", "ocupantes")
    : "";
}

/** Complemento dos convites na retirada de cargo do setor, ou "" sem convites. */
function jobTitleInvitationsNote(count) {
  if (count === 0) return "";
  if (count === 1) return "Ao retirar, 1 convite pendente será cancelado.";

  return `Ao retirar, ${count} convites pendentes para os cargos retirados neste setor serão cancelados.`;
}

/**
 * `JOB_TITLE_HAS_LINKED_USERS` na retirada de cargo do setor (VINC 12.2), a
 * partir de `details.jobTitles` e `details.effects`: `{ title, description }`.
 */
export function describeBlockedJobTitles(details) {
  const jobTitles = Array.isArray(details?.jobTitles) ? details.jobTitles : [];
  const note = jobTitleInvitationsNote(pendingInvitationsOf(details));
  const withNote = (text) => (note ? `${text}\n\n${note}` : text);

  if (jobTitles.length === 1) {
    const [jobTitle] = jobTitles;

    return {
      title: "Não é possível retirar o cargo",
      description: withNote(
        `${jobTitle.name} tem ${occupantsOf(jobTitle) || "ocupantes"} neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.`,
      ),
    };
  }

  const list = jobTitles
    .map((jobTitle) => {
      const occupants = occupantsOf(jobTitle);
      return occupants ? `${jobTitle.name}: ${occupants}` : jobTitle.name;
    })
    .join("\n");

  return {
    title: "Não é possível retirar os cargos",
    description: withNote(
      `Alguns cargos têm ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.${list ? `\n\n${list}` : ""}`,
    ),
  };
}

/**
 * Filtro da lista de usuários para "Ver colaboradores" (DOC-066 b6 a b8): o
 * primeiro setor ou cargo bloqueado; os demais aparecem na lista do pop-up.
 * `null` quando `details` não identifica nenhum.
 */
export function collaboratorsFilterOf(details) {
  const sectorId = Array.isArray(details?.sectors) ? details.sectors[0]?.id : undefined;
  if (sectorId) return { sectorId };

  const jobTitleId = Array.isArray(details?.jobTitles) ? details.jobTitles[0]?.id : undefined;
  if (jobTitleId) return { jobTitleId };

  return null;
}
