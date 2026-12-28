// Tipos de cadastro que têm rascunho (SPEC-014, FR-004). Não há tipo para as
// edições nem para o autocadastro da SPEC-017 (FR-015, DEC-074 q4).
export const DRAFT_FORM_TYPES = Object.freeze({
  PROPERTY: "property",
  SECTOR: "sector",
  JOB_TITLE: "jobTitle",
  FILE_UPLOAD: "fileUpload",
  INVITATION: "invitation",
});

const VALID_FORM_TYPES = new Set(Object.values(DRAFT_FORM_TYPES));

/** Indica se o valor é um dos tipos de cadastro com rascunho. */
export function isDraftFormType(formType) {
  return VALID_FORM_TYPES.has(formType);
}
