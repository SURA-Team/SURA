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

export function getSectorPresenceLabel(presence) {
  return (
    SECTOR_PRESENCE_OPTIONS.find((option) => option.value === presence)
      ?.label ?? "Nenhuma propriedade"
  );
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

/** "70 hotéis", "1 sede"; em hotéis e sedes, "propriedades". */
export function formatSectorPropertiesCount(count, presence) {
  const [singular, plural] = PROPERTY_NOUNS[presence] ?? [
    "propriedade",
    "propriedades",
  ];

  return pluralize(count, singular, plural);
}

export function formatCollaboratorsCount(count) {
  return pluralize(count, "colaborador", "colaboradores");
}
