// Motivo de recusa de cada colaborador do lote (SPEC-018, pesquisa D8): a
// resposta de `transferUser` vira uma chave, e a chave, o texto da DEC-109 (q1).
// O código técnico do servidor nunca chega à tela (FR-015).

export const TRANSFER_REASON = Object.freeze({
  SECTOR_MISSING: "sectorMissing",
  JOB_TITLE_MISSING: "jobTitleMissing",
  DESTINATION_UNAVAILABLE: "destinationUnavailable",
  OUT_OF_REACH: "outOfReach",
  NOT_AVAILABLE: "notAvailable",
  LINK_CHANGED: "linkChanged",
  ALREADY_THERE: "alreadyThere",
  LAST_MANAGER: "lastManager",
  PRIMARY_MANAGER: "primaryManager",
  GENERIC: "generic",
});

const BY_FIELD = Object.freeze({
  sectorId: TRANSFER_REASON.SECTOR_MISSING,
  jobTitleId: TRANSFER_REASON.JOB_TITLE_MISSING,
  propertyId: TRANSFER_REASON.DESTINATION_UNAVAILABLE,
});

const BY_STATUS = Object.freeze({
  403: TRANSFER_REASON.OUT_OF_REACH,
  404: TRANSFER_REASON.NOT_AVAILABLE,
});

const BY_CODE = Object.freeze({
  USER_ALREADY_INACTIVE: TRANSFER_REASON.NOT_AVAILABLE,
  USER_LINK_CHANGED: TRANSFER_REASON.LINK_CHANGED,
  USER_INVALID_STATE: TRANSFER_REASON.LINK_CHANGED,
  TRANSFER_SAME_DESTINATION: TRANSFER_REASON.ALREADY_THERE,
  USER_IS_LAST_PROPERTY_MANAGER: TRANSFER_REASON.LAST_MANAGER,
  USER_IS_PRIMARY_PROPERTY_MANAGER: TRANSFER_REASON.PRIMARY_MANAGER,
});

const TEXTS = Object.freeze({
  [TRANSFER_REASON.SECTOR_MISSING]: "A propriedade de destino não tem o setor deste colaborador.",
  [TRANSFER_REASON.JOB_TITLE_MISSING]:
    "O cargo deste colaborador não está disponível na propriedade de destino.",
  [TRANSFER_REASON.DESTINATION_UNAVAILABLE]: "A propriedade de destino não está mais disponível.",
  [TRANSFER_REASON.OUT_OF_REACH]: "Seu perfil não permite transferir este colaborador.",
  [TRANSFER_REASON.NOT_AVAILABLE]: "Este colaborador não está mais ativo.",
  [TRANSFER_REASON.LINK_CHANGED]: "Os dados deste colaborador mudaram. Atualize a lista e confira.",
  [TRANSFER_REASON.ALREADY_THERE]: "Este colaborador já está na propriedade de destino.",
  [TRANSFER_REASON.LAST_MANAGER]:
    "É o único responsável pela propriedade. Indique outro responsável e transfira pelo detalhe do usuário.",
  [TRANSFER_REASON.PRIMARY_MANAGER]:
    "É o responsável principal. Transfira pelo detalhe do usuário para escolher o novo principal.",
  [TRANSFER_REASON.GENERIC]: "Não foi possível transferir este colaborador.",
});

/** Motivo da recusa; o que a D8 não conhece é `generic`. */
export function refusalReason({ status, code, details } = {}) {
  const byField = status === 400 ? BY_FIELD[details?.field] : undefined;

  return byField ?? BY_STATUS[status] ?? BY_CODE[code] ?? TRANSFER_REASON.GENERIC;
}

export function describeReason(reason) {
  return TEXTS[reason] ?? TEXTS[TRANSFER_REASON.GENERIC];
}
