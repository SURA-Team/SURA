// Motivos de recusa (SPEC-018, T030 e T038; pesquisa D8 e DEC-109, q1).
import { TRANSFER_REASON, describeReason, refusalReason } from "../collaborator-transfer-reasons";

it.each([
  [400, "VALIDATION_ERROR", "sectorId", "A propriedade de destino não tem o setor deste colaborador."],
  [
    400,
    "VALIDATION_ERROR",
    "jobTitleId",
    "O cargo deste colaborador não está disponível na propriedade de destino.",
  ],
  [400, "VALIDATION_ERROR", "propertyId", "A propriedade de destino não está mais disponível."],
  [403, "FORBIDDEN", undefined, "Seu perfil não permite transferir este colaborador."],
  [404, "USER_NOT_FOUND", undefined, "Este colaborador não está mais ativo."],
  [409, "USER_ALREADY_INACTIVE", undefined, "Este colaborador não está mais ativo."],
  [
    409,
    "USER_LINK_CHANGED",
    undefined,
    "Os dados deste colaborador mudaram. Atualize a lista e confira.",
  ],
  [
    409,
    "USER_INVALID_STATE",
    undefined,
    "Os dados deste colaborador mudaram. Atualize a lista e confira.",
  ],
  [
    409,
    "TRANSFER_SAME_DESTINATION",
    undefined,
    "Este colaborador já está na propriedade de destino.",
  ],
  [
    409,
    "USER_IS_LAST_PROPERTY_MANAGER",
    undefined,
    "É o único responsável pela propriedade. Indique outro responsável e transfira pelo detalhe do usuário.",
  ],
  [
    409,
    "USER_IS_PRIMARY_PROPERTY_MANAGER",
    undefined,
    "É o responsável principal. Transfira pelo detalhe do usuário para escolher o novo principal.",
  ],
  // O que a D8 não conhece tem texto próprio.
  [400, "VALIDATION_ERROR", "expectedLink", "Não foi possível transferir este colaborador."],
  [400, "USER_WITHOUT_ROLES", undefined, "Não foi possível transferir este colaborador."],
  [409, "CODIGO_NOVO", undefined, "Não foi possível transferir este colaborador."],
])("%i %s %s", (status, code, field, text) => {
  expect(describeReason(refusalReason({ status, code, details: field ? { field } : undefined }))).toBe(
    text,
  );
});

it("todo motivo tem texto, e um motivo desconhecido também", () => {
  const generic = describeReason(TRANSFER_REASON.GENERIC);
  const others = Object.values(TRANSFER_REASON).filter((reason) => reason !== TRANSFER_REASON.GENERIC);

  for (const reason of others) expect(describeReason(reason)).not.toBe(generic);
  expect(describeReason("motivo-novo")).toBe(generic);
});
