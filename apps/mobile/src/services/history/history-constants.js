// Vocabulário do histórico da estrutura, do contrato
// `estrutura-organizacional.openapi.yaml` (`HistoryAction`, `HistoryOrigin` e
// `HistoryChange.field`), com os rótulos usados pelas telas e pelo CSV do mock.

/** Itens por consulta: "Mostrar mais 10" (HIST 12.08). */
export const HISTORY_PAGE_SIZE = 10;

export const HISTORY_ACTIONS = Object.freeze({
  CREATED: "created",
  UPDATED: "updated",
  INACTIVATED: "inactivated",
  ACTIVATED: "activated",
  MANAGERS_CHANGED: "managersChanged",
  LINKS_CHANGED: "linksChanged",
});

// Rótulos das ações (seção 4.6 da Especificação de UX/UI — Estrutura
// Organizacional).
export const HISTORY_ACTION_LABELS = Object.freeze({
  [HISTORY_ACTIONS.CREATED]: "Cadastro",
  [HISTORY_ACTIONS.UPDATED]: "Edição",
  [HISTORY_ACTIONS.INACTIVATED]: "Inativação",
  [HISTORY_ACTIONS.ACTIVATED]: "Reativação",
  [HISTORY_ACTIONS.MANAGERS_CHANGED]: "Troca de responsáveis",
  [HISTORY_ACTIONS.LINKS_CHANGED]: "Vínculos",
});

// Causa do efeito automático, com os textos da tabela de `HistoryOrigin`.
export const HISTORY_ORIGIN_LABELS = Object.freeze({
  userTransferred: "Transferência do responsável",
  userInactivated: "Inativação do responsável",
  propertyInactivated: "Inativação da propriedade",
  sectorRemovedFromType: "Retirada do setor do tipo",
  propertyTypeSectorsChanged: "Mudança dos setores do tipo de propriedade",
  sectorInactivated: "Inativação do setor",
  parentJobTitleInactivated: "Inativação do cargo superior",
  parentJobTitleDeleted: "Exclusão do cargo superior",
});

// Rótulos dos campos, os mesmos do cadastro e da edição.
export const HISTORY_FIELD_LABELS = Object.freeze({
  name: "Nome",
  document: "CNPJ",
  zipCode: "CEP",
  stateCode: "Estado",
  city: "Cidade",
  addressLine: "Endereço",
  phone: "Telefone de contato",
  email: "E-mail",
  notes: "Observações",
  photoFileId: "Foto",
  photoDescription: "Descrição da foto",
  type: "Tipo",
  description: "Descrição",
  managers: "Responsáveis",
  sectors: "Setores",
  jobTitles: "Cargos",
  propertyTypes: "Tipos de propriedade",
  parentJobTitleId: "Cargo superior",
});

/** `details.reason` da exportação acima do teto de itens (SPEC-012, pesquisa D9). */
export const HISTORY_EXPORT_LIMIT_REASON = "export_limit_exceeded";
