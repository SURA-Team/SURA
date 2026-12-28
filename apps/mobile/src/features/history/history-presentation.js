import {
  EMPTY_CHANGE_VALUE,
  MANAGER_NAME_UNAVAILABLE,
  formatDate,
  formatDocument,
  formatPhone,
  formatZipCode,
} from "@/features/properties/property-presentation";
import { getSectorTypeLabel } from "@/features/sectors/sector-presentation";
import {
  HISTORY_ACTIONS,
  HISTORY_ACTION_LABELS,
  HISTORY_FIELD_LABELS,
  HISTORY_ORIGIN_LABELS,
} from "@/services/history/history-service";

// Apresentação dos itens do histórico da estrutura (SPEC-012; HIST 12.08 a
// 12.10 e PROP 09.30): título, ícone, quem fez, campos com o valor anterior e o
// novo e motivo. Os nomes são os gravados no item e podem vir `null` (FR-014).
// Código técnico, identificador e nome de campo nunca vão para a tela: a ação, o
// campo e a origem que o aplicativo não conhece têm um texto neutro.

/** De quem é o histórico: muda os títulos, os rótulos e o filtro. */
export const HISTORY_SUBJECTS = Object.freeze({
  PROPERTY: "property",
  SECTOR: "sector",
  JOB_TITLE: "jobTitle",
  PROPERTY_SECTOR: "propertySector",
});

const { PROPERTY, SECTOR, JOB_TITLE, PROPERTY_SECTOR } = HISTORY_SUBJECTS;

const UNKNOWN_ACTION = "Alteração registrada";
const UNKNOWN_FIELD = "Outro dado";
const UNKNOWN_ORIGIN = "Alteração automática";

// O registro em cada histórico; os itens de dados do setor na propriedade são do
// próprio setor.
const RECORD_NOUNS = Object.freeze({
  [PROPERTY]: "a propriedade",
  [SECTOR]: "o setor",
  [JOB_TITLE]: "o cargo",
  [PROPERTY_SECTOR]: "o setor",
});

// Rótulos do cadastro e da edição em que o campo leva o nome do registro.
const SECTOR_FIELD_LABELS = Object.freeze({ name: "Nome do setor", type: "Tipo do setor" });
const FIELD_LABELS_BY_SUBJECT = Object.freeze({
  [PROPERTY]: Object.freeze({ name: "Nome da propriedade" }),
  [SECTOR]: SECTOR_FIELD_LABELS,
  [JOB_TITLE]: Object.freeze({ name: "Nome do cargo", description: "Descrição do cargo" }),
  [PROPERTY_SECTOR]: SECTOR_FIELD_LABELS,
});

const PROPERTY_TYPE_GROUPS = Object.freeze({ hotel: "Hotéis", headquarters: "Sedes" });

const VALUE_FORMATS = Object.freeze({
  document: formatDocument,
  zipCode: formatZipCode,
  phone: formatPhone,
  type: getSectorTypeLabel,
});

/** Valor próprio do mapa, sem alcançar o que ele herda de `Object`. */
function lookup(map, key) {
  return Object.hasOwn(map, key) ? map[key] : undefined;
}

function listOf(value) {
  if (Array.isArray(value)) return value;
  return value === null || value === undefined || value === "" ? [] : [value];
}

/** Nomes gravados das referências, na ordem; sem o nome, o texto de indisponível. */
function referenceNames(value, references) {
  if (Array.isArray(references)) {
    return references.map((reference) => reference?.name || MANAGER_NAME_UNAVAILABLE);
  }
  return listOf(value).map(() => MANAGER_NAME_UNAVAILABLE);
}

function joinValues(values) {
  return values.length > 0 ? values.join(", ") : EMPTY_CHANGE_VALUE;
}

function sameList(previous, next) {
  return (
    previous.length === next.length && previous.every((value, index) => value === next[index])
  );
}

/** Marca "(principal)" no nome de quem tem o identificador do principal. */
function markPrimaryById(names, ids, primaryId) {
  return names.map((name, index) =>
    primaryId && ids[index] === primaryId ? `${name} (principal)` : name,
  );
}

/**
 * Responsáveis, com o principal. O item traz quem era o principal antes e depois
 * (`previousPrimaryId` e `newPrimaryId`, SPEC-012, pesquisa D17), e `null` diz
 * que a lista não tinha principal, como a do setor depois de um encerramento
 * automático (RN-ORG-47).
 */
function describeManagers(change, subject, origin) {
  if (Object.hasOwn(change, "previousPrimaryId") || Object.hasOwn(change, "newPrimaryId")) {
    const previousIds = listOf(change.previousValue);
    const nextIds = listOf(change.newValue);
    return {
      before: joinValues(
        markPrimaryById(
          referenceNames(change.previousValue, change.previousReferences),
          previousIds,
          change.previousPrimaryId,
        ),
      ),
      after: joinValues(
        markPrimaryById(
          referenceNames(change.newValue, change.newReferences),
          nextIds,
          change.newPrimaryId,
        ),
      ),
    };
  }
  return describeManagersWithoutPrimary(change, subject, origin);
}

/**
 * Item gravado antes de `previousPrimaryId` e `newPrimaryId`: o principal vem na
 * primeira posição (contrato). Quando as duas listas são iguais, o que mudou foi
 * a definição do principal (pesquisa D15), e a anterior aparece sem ele. No setor
 * na propriedade, o efeito automático que encerra o principal deixa os demais sem
 * principal (RN-ORG-47), menos quando resta um só, que passa a ser o principal
 * (RN-ORG-44).
 */
function describeManagersWithoutPrimary(change, subject, origin) {
  const markPrimary = (names) =>
    names.map((name, index) => (index === 0 ? `${name} (principal)` : name));
  const previous = referenceNames(change.previousValue, change.previousReferences);
  const next = referenceNames(change.newValue, change.newReferences);
  const onlyPrimaryChanged = sameList(listOf(change.previousValue), listOf(change.newValue));
  const primaryEnded =
    subject === PROPERTY_SECTOR &&
    Boolean(origin) &&
    next.length > 1 &&
    !listOf(change.newValue).includes(listOf(change.previousValue)[0]);

  return {
    before: joinValues(onlyPrimaryChanged ? previous : markPrimary(previous)),
    after: joinValues(primaryEnded ? next : markPrimary(next)),
  };
}

function describePropertyTypes(types) {
  return joinValues(
    listOf(types).map((type) => lookup(PROPERTY_TYPE_GROUPS, type) ?? "Tipo não informado"),
  );
}

function describePlainValue(field, value) {
  if (value === null || value === undefined || value === "") return EMPTY_CHANGE_VALUE;

  const format = lookup(VALUE_FORMATS, field);
  return format ? format(String(value)) : String(value);
}

const REFERENCE_FIELDS = new Set(["sectors", "jobTitles", "parentJobTitleId"]);

/**
 * Um campo alterado: `{ field, label, before, after }`. A foto, cujos valores
 * são identificadores de arquivo (pesquisa D11), e o campo que o aplicativo não
 * conhece vêm só com o rótulo. `origin` é a do item, no efeito automático.
 */
export function describeHistoryChange(change, subject, origin) {
  const { field } = change;
  const label =
    lookup(FIELD_LABELS_BY_SUBJECT[subject] ?? {}, field) ?? lookup(HISTORY_FIELD_LABELS, field);

  if (!label) return { field, label: UNKNOWN_FIELD };
  if (field === "photoFileId") return { field, label };
  if (field === "managers") return { field, label, ...describeManagers(change, subject, origin) };
  if (field === "propertyTypes") {
    return {
      field,
      label,
      before: describePropertyTypes(change.previousValue),
      after: describePropertyTypes(change.newValue),
    };
  }
  if (REFERENCE_FIELDS.has(field)) {
    return {
      field,
      label,
      before: joinValues(referenceNames(change.previousValue, change.previousReferences)),
      after: joinValues(referenceNames(change.newValue, change.newReferences)),
    };
  }

  return {
    field,
    label,
    before: describePlainValue(field, change.previousValue),
    after: describePlainValue(field, change.newValue),
  };
}

/**
 * O único item incluído ou retirado de uma lista: `{ added: id }` ou
 * `{ removed: id }`; `null` quando mudou mais de um.
 */
function singleDifference(change) {
  const previous = listOf(change.previousValue);
  const next = listOf(change.newValue);
  const added = next.filter((value) => !previous.includes(value));
  const removed = previous.filter((value) => !next.includes(value));

  if (added.length === 1 && removed.length === 0) return { added: added[0] };
  if (removed.length === 1 && added.length === 0) return { removed: removed[0] };
  return null;
}

function nameOfReference(change, id) {
  return [...(change.newReferences ?? []), ...(change.previousReferences ?? [])].find(
    (reference) => reference?.id === id,
  )?.name;
}

/** "vinculou o setor Compras", ou `generic` sem um item só ou sem o nome dele. */
function describeLink(change, nameOf, { added, removed, generic }) {
  const difference = singleDifference(change);
  const name = difference ? nameOf(difference.added ?? difference.removed) : null;

  if (!name) return generic;
  return difference.added ? added(name) : removed(name);
}

function describeLinksAction(entry, subject) {
  const change = entry.changes?.[0];
  const byReference = (id) => nameOfReference(change, id);

  if (change?.field === "parentJobTitleId") return "trocou o cargo superior";
  if (change?.field === "jobTitles") {
    // O PROP 09.30 diz "editou", e o HIST 12.09, "mudou".
    return subject === PROPERTY_SECTOR ? "editou os cargos do setor" : "mudou os cargos do setor";
  }
  if (change?.field === "propertyTypes") {
    return describeLink(change, (type) => lookup(PROPERTY_TYPE_GROUPS, type), {
      added: (name) => `incluiu o setor no tipo ${name}`,
      removed: (name) => `retirou o setor do tipo ${name}`,
      generic: "mudou os tipos de propriedade do setor",
    });
  }
  if (change?.field === "sectors" && subject === JOB_TITLE) {
    return describeLink(change, byReference, {
      added: (name) => `incluiu o cargo no setor ${name}`,
      removed: (name) => `retirou o cargo do setor ${name}`,
      generic: "mudou os setores do cargo",
    });
  }
  if (change?.field === "sectors") {
    return describeLink(change, byReference, {
      added: (name) => `vinculou o setor ${name}`,
      removed: (name) => `desvinculou o setor ${name}`,
      generic: "mudou os setores da propriedade",
    });
  }

  return "mudou os vínculos";
}

const CONTACT_FIELDS = Object.freeze(["phone", "email"]);
const PHOTO_FIELDS = Object.freeze(["photoFileId", "photoDescription"]);

/** A foto trocada por outra; incluí-la ou retirá-la é uma edição comum (HIST 12.01). */
function isPhotoReplacement({ action, changes }) {
  const photo = changes?.find((change) => change.field === "photoFileId");

  return (
    action === HISTORY_ACTIONS.UPDATED &&
    Boolean(photo?.previousValue && photo.newValue) &&
    changes.every((change) => PHOTO_FIELDS.includes(change.field))
  );
}

function describeUpdateAction(entry, noun, subject) {
  const fields = (entry.changes ?? []).map((change) => change.field);

  if (isPhotoReplacement(entry)) return "trocou a foto da propriedade";
  // HIST 12.03.
  if (subject === JOB_TITLE && fields.length === 1 && fields[0] === "description") {
    return "editou a descrição";
  }
  if (fields.length === 1 && fields[0] === "name") return `renomeou ${noun}`;
  if (fields.length > 0 && fields.every((field) => CONTACT_FIELDS.includes(field))) {
    return "editou o contato";
  }
  return `editou ${noun}`;
}

/** O que a pessoa fez, depois do nome dela; `null` na ação desconhecida. */
function describeAction(entry, subject) {
  const noun = RECORD_NOUNS[subject] ?? "o registro";

  switch (entry.action) {
    case HISTORY_ACTIONS.CREATED:
      return `cadastrou ${noun}`;
    case HISTORY_ACTIONS.UPDATED:
      return describeUpdateAction(entry, noun, subject);
    case HISTORY_ACTIONS.INACTIVATED:
      return `inativou ${noun}`;
    case HISTORY_ACTIONS.ACTIVATED:
      return `reativou ${noun}`;
    case HISTORY_ACTIONS.MANAGERS_CHANGED:
      return subject === PROPERTY_SECTOR ? "alterou os responsáveis" : "trocou os responsáveis";
    case HISTORY_ACTIONS.LINKS_CHANGED:
      return describeLinksAction(entry, subject);
    default:
      return null;
  }
}

/**
 * "Responsabilidade de Roberto Lima encerrada" (PROP 09.30): o efeito automático
 * que só retirou responsáveis. `null` nos demais itens.
 */
function describeEndedManager(entry) {
  if (entry.action !== HISTORY_ACTIONS.MANAGERS_CHANGED || !entry.origin) return null;

  const change = (entry.changes ?? []).find(({ field }) => field === "managers");
  if (!change) return null;
  const next = listOf(change.newValue);
  const removed = listOf(change.previousValue).filter((id) => !next.includes(id));
  if (removed.length === 0 || next.length + removed.length !== listOf(change.previousValue).length) {
    return null;
  }
  if (removed.length > 1) return "Responsabilidades encerradas";

  const name = nameOfReference(change, removed[0]);
  return name ? `Responsabilidade de ${name} encerrada` : "Responsabilidade encerrada";
}

const ACTION_ICONS = Object.freeze({
  [HISTORY_ACTIONS.CREATED]: "plus",
  [HISTORY_ACTIONS.UPDATED]: "edit",
  // Os frames desta fase não desenham a inativação: é o ícone do encerramento.
  [HISTORY_ACTIONS.INACTIVATED]: "x-circle",
  [HISTORY_ACTIONS.ACTIVATED]: "refresh",
  [HISTORY_ACTIONS.MANAGERS_CHANGED]: "user",
  [HISTORY_ACTIONS.LINKS_CHANGED]: "link",
});

function iconOf(entry, subject, isEnded) {
  if (isEnded) return "x-circle";
  if (isPhotoReplacement(entry)) return "image";

  const field = entry.changes?.[0]?.field;
  if (entry.action === HISTORY_ACTIONS.LINKS_CHANGED && field === "parentJobTitleId") {
    return "sort-down";
  }
  if (entry.action === HISTORY_ACTIONS.LINKS_CHANGED && field === "jobTitles") {
    return subject === PROPERTY_SECTOR ? "edit" : "list";
  }

  return lookup(ACTION_ICONS, entry.action) ?? "clock-outline";
}

function pad(number) {
  return String(number).padStart(2, "0");
}

/** "14:32", no fuso do aparelho; "" na data inválida. */
function formatTime(isoDate) {
  const date = new Date(isoDate);
  return Number.isNaN(date.getTime()) ? "" : `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Motivo digitado ou, no efeito automático, a causa dele (pesquisa D4). */
function describeReason(entry) {
  if (entry.reason) return `Motivo: ${entry.reason}`;
  if (!entry.origin) return null;
  return `Motivo: ${lookup(HISTORY_ORIGIN_LABELS, entry.origin) ?? UNKNOWN_ORIGIN}`;
}

/**
 * Um item pronto para a linha do tempo: `{ id, title, icon, byline, reason,
 * changes }`. Sem o nome de quem fez, o título é o rótulo da ação, e a linha
 * abaixo dele diz que o nome está indisponível.
 */
export function describeHistoryEntry(entry, subject) {
  const ended = describeEndedManager(entry);
  const action = describeAction(entry, subject);
  const actorName = entry.actor?.name;
  const title =
    ended ??
    (action && actorName
      ? `${actorName} ${action}`
      : (lookup(HISTORY_ACTION_LABELS, entry.action) ?? UNKNOWN_ACTION));

  return {
    id: entry.id,
    title,
    icon: iconOf(entry, subject, Boolean(ended)),
    byline: [actorName || MANAGER_NAME_UNAVAILABLE, formatTime(entry.occurredAt)]
      .filter(Boolean)
      .join(" · "),
    reason: describeReason(entry),
    changes: (entry.changes ?? []).map((change) =>
      describeHistoryChange(change, subject, entry.origin),
    ),
  };
}

/** "1 evento" ou "N eventos". */
export function formatEventsCount(count) {
  return `${count} ${count === 1 ? "evento" : "eventos"}`;
}

/** "Mostrando 6 de 14 eventos". */
export function formatHistorySummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${formatEventsCount(totalItems)}`;
}

/** "Hoje", "Ontem" ou "dd/mm/aaaa", no fuso do aparelho. */
function formatDay(isoDate, now) {
  const label = formatDate(isoDate);
  if (label === formatDate(now)) return "Hoje";
  if (label === formatDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1))) {
    return "Ontem";
  }
  return label || "Data não informada";
}

/**
 * A linha de apoio do item no bloco "Histórico recente": "Nome · quando". De
 * hoje, a propriedade mostra só a hora (HIST 12.01), e o setor e o cargo, "Hoje,
 * 09:40" (HIST 12.02 e 12.03); de ontem, "Ontem, 16:45"; antes disso, só a data.
 */
export function describeRecentMoment(entry, subject, now = new Date()) {
  const day = formatDay(entry.occurredAt, now);
  const time = formatTime(entry.occurredAt);
  let moment = day;

  if (day === "Hoje") moment = subject === PROPERTY ? time : `Hoje, ${time}`;
  else if (day === "Ontem") moment = `Ontem, ${time}`;

  return `${entry.actor?.name || MANAGER_NAME_UNAVAILABLE} · ${moment}`;
}

/** Itens agrupados por dia, na ordem recebida: `[{ key, label, entries }]`. */
export function groupHistoryByDay(entries, now = new Date()) {
  const groups = [];

  for (const entry of entries) {
    const label = formatDay(entry.occurredAt, now);
    const current = groups[groups.length - 1];
    if (current?.label === label) current.entries.push(entry);
    else groups.push({ key: `${label}-${entry.id}`, label, entries: [entry] });
  }

  return groups;
}
