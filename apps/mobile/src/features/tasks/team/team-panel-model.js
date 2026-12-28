import { relativeDayOf, shortDate, timeLabelOf } from "@/features/tasks/my-tasks-model";
import { TASK_FAILURE, taskFailureOf } from "@/features/tasks/task-form-model";
import { TASK_DUE_GROUPS, TASK_ERROR_CODES } from "@/services/tasks/tasks-service";

// Modelo do Painel da equipe (SPEC-038; frames TAR 38.01 a 38.16): os textos e as
// opções que as telas montam com o que `getTeamPanel` devolve. Quem é da equipe, os
// números e quem pode receber tarefa (`canAssign`) são do servidor (constituição,
// princípio VIII).

const plural = (count, one, many) => `${count} ${count === 1 ? one : many}`;

/** "6 pessoas". */
export const peopleLabelOf = (count) => plural(count, "pessoa", "pessoas");

/** "1 aberta" ou "3 abertas". */
export const openLabelOf = (member) => plural(member.openCount, "aberta", "abertas");

/** "1 atrasada" ou "0 atrasadas". */
export const overdueLabelOf = (member) => plural(member.overdueCount, "atrasada", "atrasadas");

/** "Camareira · Hotel Batel", ou só a propriedade de quem está sem cargo. */
export const memberDetailOf = (member) =>
  [member.jobTitleName, member.propertyName].filter(Boolean).join(" · ");

/** "João", para "Atribuir tarefa a João" (TAR 38.11). */
export const firstNameOf = (name) => name.trim().split(/\s+/)[0];

/** Como as telas da equipe tratam a falha de uma carga. */
export const TEAM_FAILURE = Object.freeze({
  ...TASK_FAILURE,
  /** 403 de quem não é gestor de ninguém: o aviso do TAR 38.06 (cenário 1.6). */
  NOT_MANAGER: "notManager",
  /** 404: a pessoa não é, ou deixou de ser, da equipe (cenário 2.5). */
  UNAVAILABLE: "unavailable",
});

export function teamFailureOf(error) {
  if (error?.code === TASK_ERROR_CODES.TASK_TEAM_NOT_MANAGER) return TEAM_FAILURE.NOT_MANAGER;
  if (error?.code === TASK_ERROR_CODES.TASK_NOT_FOUND) return TEAM_FAILURE.UNAVAILABLE;

  return taskFailureOf(error);
}

// --- Filtro --------------------------------------------------------------------

/** Sem filtro: todas as unidades do gestor. */
export const NO_FILTER = Object.freeze({ propertyId: null, sectorId: null });

export const hasFilter = (filter) => filter.propertyId !== null;

/** Só quem tem mais de uma unidade vê o filtro (cenário 4.3). */
export const canFilter = (units) => units.length > 1;

/** Os parâmetros de `getTeamPanel`: o setor só vai com a propriedade. */
export function filterParamsOf({ propertyId, sectorId }) {
  if (propertyId === null) return {};

  return sectorId === null ? { propertyId } : { propertyId, sectorId };
}

/** As unidades que o filtro mostra. */
export function unitsOfFilter(units, { propertyId, sectorId }) {
  return units.filter(
    (unit) =>
      (propertyId === null || unit.propertyId === propertyId) &&
      (sectorId === null || unit.sectorId === sectorId),
  );
}

export const propertyNameOf = (units, propertyId) =>
  units.find((unit) => unit.propertyId === propertyId)?.propertyName;

export const sectorNameOf = (units, sectorId) =>
  units.find((unit) => unit.sectorId === sectorId)?.sectorName;

/** As propriedades das unidades, uma vez cada, na ordem do servidor. */
export function propertyOptionsOf(units) {
  const options = new Map(
    units.map(({ propertyId, propertyName }) => [propertyId, { label: propertyName, value: propertyId }]),
  );

  return [...options.values()];
}

/** Uma opção de setor é uma unidade: o mesmo setor existe em mais de uma propriedade. */
const unitKey = ({ propertyId, sectorId }) => `${propertyId}/${sectorId}`;

/**
 * Os setores da propriedade escolhida. Sem propriedade, e com mais de uma, o nome leva
 * a propriedade ("Governança · Hotel Batel"), e a escolha vale para as duas: o setor
 * sozinho não é um filtro do contrato.
 */
export function sectorOptionsOf(units, propertyId) {
  const hasPropertyName = propertyId === null && propertyOptionsOf(units).length > 1;

  return unitsOfFilter(units, { propertyId, sectorId: null }).map((unit) => ({
    label: hasPropertyName ? `${unit.sectorName} · ${unit.propertyName}` : unit.sectorName,
    value: unitKey(unit),
  }));
}

export const sectorValueOf = (filter) => (filter.sectorId === null ? null : unitKey(filter));

/** O filtro com a propriedade trocada: o setor da anterior sai. */
export const withProperty = (filter, propertyId) =>
  filter.propertyId === propertyId ? filter : { propertyId, sectorId: null };

/** O filtro com a opção de setor escolhida, que leva a propriedade dela. */
export function withSector(units, value) {
  const unit = units.find((candidate) => unitKey(candidate) === value);

  return unit ? { propertyId: unit.propertyId, sectorId: unit.sectorId } : NO_FILTER;
}

// --- Textos do painel ------------------------------------------------------------

/** "Governança" vira "governança"; a sigla, como "TI", fica como está. */
const lowerSector = (name) =>
  name
    .split(" ")
    .map((word) => (word.length > 1 && word === word.toUpperCase() ? word : word.toLowerCase()))
    .join(" ");

/**
 * Linha abaixo do título: "Equipe de hospedagem · Hotel Batel · 6 pessoas" (TAR
 * 38.01), "2 equipes · 2 propriedades · 9 pessoas" (38.08) ou, com o filtro numa
 * unidade só, "Governança · Hotel Batel · 3 pessoas" (38.10).
 */
export function subtitleOf({ units, members }, filter = NO_FILTER) {
  const shown = unitsOfFilter(units, filter);
  const people = peopleLabelOf(members.length);

  if (shown.length === 1) {
    const [{ propertyName, sectorName }] = shown;
    const team = hasFilter(filter) ? sectorName : `Equipe de ${lowerSector(sectorName)}`;

    return `${team} · ${propertyName} · ${people}`;
  }

  return [
    plural(shown.length, "equipe", "equipes"),
    plural(propertyOptionsOf(shown).length, "propriedade", "propriedades"),
    people,
  ].join(" · ");
}

/** Se a equipe tem pessoas e nenhuma tarefa, nem concluída (TAR 38.03). */
export function isTeamIdle({ indicators, members }) {
  return members.length > 0 && indicators.open === 0 && indicators.completedLast30Days === 0;
}

/** "Atualizado às 09:42", ou com o dia, quando não é hoje. */
export function updatedLabelOf(generatedAt, now = new Date()) {
  const date = new Date(generatedAt);
  const day = relativeDayOf(date, now)?.toLowerCase() ?? `em ${shortDate(date, now)}`;

  return day === "hoje" ? `Atualizado às ${timeLabelOf(date)}` : `Atualizado ${day} às ${timeLabelOf(date)}`;
}

/**
 * Faixa de sem conexão, com a hora dos dados na tela (TAR 38.05).
 *
 * @param {boolean} [options.canAssign] `false` na pessoa que não pode receber tarefa do
 * gestor: a frase de "Atribuir tarefa" não cabe.
 */
export function teamOfflineMessageOf(generatedAt, { canAssign = true, now = new Date() } = {}) {
  const date = new Date(generatedAt);
  const day = relativeDayOf(date, now)?.toLowerCase() ?? shortDate(date, now);
  const message = `Sem internet. Você vê os dados de ${day} às ${timeLabelOf(date)}.`;

  return canAssign ? `${message} Atribuir tarefa volta quando a internet voltar.` : message;
}

// --- Pessoa ----------------------------------------------------------------------

/** "do Hotel Batel" ou "da Pousada Andrade", pela primeira palavra do nome. */
function ofProperty(name) {
  return `${/a$/i.test(name.trim().split(/\s+/)[0]) ? "da" : "do"} ${name}`;
}

/**
 * Aviso de quem não pode receber tarefa do gestor (TAR 38.16, cenário 3.3). A
 * propriedade do gestor é a das pessoas com `canAssign`.
 *
 * O frame diz "as tarefas dela"; o contrato não traz o gênero da pessoa, e o texto
 * ficou neutro (PENDENTE, UX/UI).
 */
export function assignNoticeOf(member, members) {
  const ownProperty = members.find((candidate) => candidate.canAssign)?.propertyName;
  const colleagues = ownProperty
    ? `a colegas ${ofProperty(ownProperty)}`
    : "a colegas da sua propriedade";

  return `${member.name} é ${ofProperty(member.propertyName)}. Você acompanha as tarefas dessa pessoa, mas só atribui tarefas ${colleagues}.`;
}

/** Quantas tarefas abertas a pessoa tem, pelas contagens da lista (TAR 38.12). */
export const openCountOf = (counts) =>
  Object.values(TASK_DUE_GROUPS).reduce((total, group) => total + counts[group], 0);

/** A pessoa no item da lista dela: quem criou, ou o próprio gestor (TAR 38.11). */
export function teamTaskPersonLineOf(item, userId) {
  if (!item.createdBy) return null;

  return item.createdBy.id === userId ? "Criada por você" : `De ${item.createdBy.name}`;
}
