// Rotulos, cores de status e contagens por extenso de um setor, compartilhados
// pelas telas.

import {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

const STATUS_PRESENTATION = Object.freeze({
  [SECTOR_STATUS.ACTIVE]: Object.freeze({
    label: "Ativo",
    background: colors.status.successBackground,
    color: colors.status.successText,
  }),
  [SECTOR_STATUS.INACTIVE]: Object.freeze({
    label: "Inativo",
    background: colors.status.neutralBackground,
    color: colors.status.neutralText,
  }),
});

/** Status desconhecido conta como inativo. */
export function getSectorStatusPresentation(status) {
  return (
    STATUS_PRESENTATION[status] ?? STATUS_PRESENTATION[SECTOR_STATUS.INACTIVE]
  );
}

// Texto de "Presente em" para o setor sem vínculo com tipo de propriedade
// (seção 5.1 das Mensagens de Estrutura Organizacional).
export const SECTOR_WITHOUT_PRESENCE_LABEL = "Não vinculado a hotéis nem a sedes";

/** Valores conhecidos da lista `presence`, sem repetição, na ordem das opções. */
function presenceValuesOf(presence) {
  const values = Array.isArray(presence) ? presence : [];

  return SECTOR_PRESENCE_OPTIONS.map((option) => option.value).filter((value) =>
    values.includes(value),
  );
}

/**
 * "Hotéis", "Sedes" ou "Hotéis e sedes"; lista vazia, que é estado válido
 * (ADR-017), tem texto próprio.
 */
export function getSectorPresenceLabel(presence) {
  const labels = presenceValuesOf(presence).map(
    (value) => SECTOR_PRESENCE_OPTIONS.find((option) => option.value === value).label,
  );

  if (labels.length === 0) return SECTOR_WITHOUT_PRESENCE_LABEL;

  return labels
    .map((label, index) => (index === 0 ? label : label.toLowerCase()))
    .join(" e ");
}

// Tipo de propriedade (`PropertyType`) de cada valor de presença. As
// propriedades em que o setor existe são as dos tipos da presença (ADR-017).
const PROPERTY_TYPE_BY_PRESENCE = Object.freeze({
  [SECTOR_PRESENCE.HOTELS]: "hotel",
  [SECTOR_PRESENCE.HEADQUARTERS]: "headquarters",
});

/** Tipos de propriedade da presença, para `listProperties` com `type`. */
export function propertyTypesOfPresence(presence) {
  return presenceValuesOf(presence).map((value) => PROPERTY_TYPE_BY_PRESENCE[value]);
}

/** Presença só em sedes: o gráfico usa a série das sedes. */
export function isHeadquartersOnly(presence) {
  const values = presenceValuesOf(presence);
  return values.length === 1 && values[0] === SECTOR_PRESENCE.HEADQUARTERS;
}

export function getSectorTypeLabel(type) {
  return (
    SECTOR_TYPE_OPTIONS.find((option) => option.value === type)?.label ??
    "Não informado"
  );
}

function pluralize(count, singular, plural) {
  return `${count} ${count === 1 ? singular : plural}`;
}

const PROPERTY_NOUNS = Object.freeze({
  [SECTOR_PRESENCE.HOTELS]: ["hotel", "hotéis"],
  [SECTOR_PRESENCE.HEADQUARTERS]: ["sede", "sedes"],
});

/** "24 hotéis", "1 sede"; nos dois tipos ou em nenhum, "propriedades". */
export function formatSectorPropertiesCount(count, presence) {
  const values = presenceValuesOf(presence);
  const [singular, plural] = (values.length === 1 && PROPERTY_NOUNS[values[0]]) || [
    "propriedade",
    "propriedades",
  ];

  return pluralize(count, singular, plural);
}

export function formatCollaboratorsCount(count) {
  return pluralize(count, "colaborador", "colaboradores");
}

/**
 * Se o nome mudou, comparando sem os espaços nas pontas: só a troca de nome
 * abre "Antes de confirmar" (SPEC-006, D16). A unicidade continua no servidor.
 */
export function hasSectorNameChanged(savedName, typedName) {
  return String(savedName ?? "").trim() !== String(typedName ?? "").trim();
}

/**
 * Campos em que a versão aberta difere da atual, relida depois do HTTP 412:
 * `{ field, label, before, after }` para nome e tipo (SPEC-006, D16).
 */
export function describeSectorVersionChanges(opened, current) {
  if (!opened || !current) return [];

  const changes = [];
  if (opened.name !== current.name) {
    changes.push({ field: "name", label: "Nome", before: opened.name, after: current.name });
  }
  if (opened.type !== current.type) {
    changes.push({
      field: "type",
      label: "Tipo",
      before: getSectorTypeLabel(opened.type),
      after: getSectorTypeLabel(current.type),
    });
  }

  return changes;
}

// Palavras de ligação que a sigla pula, como no SET 06.32 ("Gerente de
// Recepção" é GR).
const INITIALS_SKIPPED_WORDS = new Set(["de", "da", "do", "das", "dos", "e"]);

/**
 * Sigla do cargo em "Cargos do setor" (SET 06.32; SPEC-006, D14): a primeira
 * letra das duas primeiras palavras, sem as de ligação, ou as duas primeiras
 * letras de um nome de uma palavra só ("Recepcionista" é RE). As iniciais do
 * avatar de usuários (`getInitials`) não servem: dariam "GD" e "R".
 */
export function getJobTitleInitials(name) {
  const words = String(name ?? "")
    .split(/\s+/)
    .filter((word) => word && !INITIALS_SKIPPED_WORDS.has(word.toLowerCase()));
  const initials =
    words.length === 1
      ? words[0].slice(0, 2)
      : words
          .slice(0, 2)
          .map((word) => word[0])
          .join("");

  return initials.toUpperCase() || "?";
}

/**
 * Linha dos cargos na confirmação da inativação (SET 06.42; D15): nenhuma com
 * zero cargos ou com a lista sem carregar (`null`).
 */
export function describeLeavingJobTitles(count) {
  if (!Number.isInteger(count) || count <= 0) return null;

  return count === 1
    ? "1 cargo sai da lista deste setor e continua ativo nos demais setores."
    : `${count} cargos saem da lista deste setor e continuam ativos nos demais setores.`;
}

const BLOCKING_TYPE_LABELS = Object.freeze({ hotel: "Hotel", headquarters: "Sede" });

/** Rótulos dos tipos de `details.propertyTypes`, na ordem Hotel e Sede. */
export function getBlockingPropertyTypeLabels(propertyTypes) {
  const types = Array.isArray(propertyTypes) ? propertyTypes : [];

  return Object.keys(BLOCKING_TYPE_LABELS)
    .filter((type) => types.includes(type))
    .map((type) => BLOCKING_TYPE_LABELS[type]);
}

/** "Hotel", "Sede" ou "Hotel e Sede" (contracts/regras-do-aplicativo.md, seção 3). */
export function describeBlockingPropertyTypes(propertyTypes) {
  return getBlockingPropertyTypeLabels(propertyTypes).join(" e ");
}

/**
 * Complemento do bloqueio com os convites que a inativação cancelaria, só com
 * algum (`details.effects.pendingInvitationsCount`; D15).
 */
export function describePendingInvitationsEffect(count) {
  if (!Number.isInteger(count) || count <= 0) return null;

  return count === 1
    ? "Ao inativar, 1 convite pendente será cancelado."
    : `Ao inativar, ${count} convites pendentes serão cancelados.`;
}
