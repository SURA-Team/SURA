// Como um setor aparece na tela: rotulos, cores do status e as contagens por
// extenso. Fica fora dos componentes para o cartao, o grafico e o cadastro
// dizerem as mesmas coisas do mesmo jeito.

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

/** Rótulo e cores do selo de status. Um status desconhecido conta como inativo. */
export function getSectorStatusPresentation(status) {
  return (
    STATUS_PRESENTATION[status] ?? STATUS_PRESENTATION[SECTOR_STATUS.INACTIVE]
  );
}

/** "Hotéis", "Sedes" ou "Hotéis e sedes"; sem presença, diz que não há. */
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

/**
 * Em quantas propriedades o setor está, com o nome do que é contado: "70
 * hotéis", "1 sede". Um setor em hotéis e sedes conta "propriedades", porque
 * nenhum dos dois nomes sozinho estaria certo.
 */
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
