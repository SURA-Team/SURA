import { DRAFT_CONFIG } from "../../services/drafts/draft-config";

// Textos provocados pelo rascunho, iguais nos cinco cadastros (SPEC-014, D6 e
// SC-005), copiados dos frames da página SPEC 014 do Figma. Os marcados como
// "proposta" ainda esperam a confirmação da UX/UI.

export const OFFER_TITLE = "Continuar de onde parou?";

/** "07/12/2026" e "15:40", no horário do aparelho. */
function formatDate(timestamp) {
  const date = new Date(timestamp);
  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  return `${day}/${month}/${date.getFullYear()}`;
}

function formatTime(timestamp) {
  const date = new Date(timestamp);
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  return `${hours}:${minutes}`;
}

// Um modelo por tipo de cadastro (PROP 14.01, SET 14.01, CARG 14.01, ARQ 14.01
// e USR 14.01). O convite segue o modelo dos outros (DEC-112 q2), e o envio
// com 1 arquivo usa o singular (DEC-112 q1).
export const OFFER_BODY = Object.freeze({
  // Sem nome (só CNPJ ou endereço preenchidos), o texto não leva aspas vazias
  // (DEC-129; SPEC-041).
  property: ({ label, savedAt }) =>
    label
      ? `Encontramos um rascunho da propriedade "${label}", salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`
      : `Encontramos um rascunho de propriedade, salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`,
  sector: ({ label, savedAt }) =>
    `Encontramos um rascunho do setor "${label}", salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`,
  jobTitle: ({ label, savedAt }) =>
    `Encontramos um rascunho do cargo "${label}", salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`,
  fileUpload: ({ fileCount, savedAt }) =>
    `Encontramos um envio com ${fileCount} ${fileCount === 1 ? "arquivo" : "arquivos"}, salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`,
  invitation: ({ label, savedAt }) =>
    `Encontramos um rascunho do convite para "${label}", salvo neste celular em ${formatDate(savedAt)}, às ${formatTime(savedAt)}.`,
});

export const OFFER_ACTION = "Continuar de onde parou";

export const OFFER_FOOTER = `Se você começar do zero, o rascunho é apagado. Rascunhos ficam guardados por ${DRAFT_CONFIG.validityDays} dias.`;

export const SAVED_BADGE = "Rascunho salvo";

// DEC-071 q1, PROP 14.04.
export const DISCARDED = "O rascunho anterior foi descartado.";

// DEC-071 q2, PROP 14.11 e ARQ 14.02 (proposta).
export const MISSING_FILE =
  "O arquivo escolhido antes não está mais no aparelho. Escolha de novo.";

// FR-018, DEC-103 q1: no envio de arquivo, parte voltou e parte sumiu.
export const MISSING_FILES_ONE =
  "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo.";

export function MISSING_FILES_MANY(count) {
  return `${count} arquivos escolhidos antes não estão mais no aparelho. Escolha de novo.`;
}

// PROP 14.09 (proposta da UX/UI, nota da página).
export const SAVE_FAILED =
  "Não foi possível guardar o rascunho neste celular. Você pode continuar o cadastro normalmente.";

// FR-019, DEC-103 q3 (propostas).
export const FILE_SAVE_FAILED_PHOTO =
  "Não foi possível guardar a foto neste celular. Os outros dados do rascunho foram salvos.";
export const FILE_SAVE_FAILED_FILES =
  "Não foi possível guardar os arquivos neste celular. Os outros dados do rascunho foram salvos.";

// PROP 14.08 e PROP 14.10: mostrados pelo formulário, não pelo gancho.
export const SUBMIT_FAILED =
  "Não foi possível cadastrar. Seu rascunho continua salvo neste celular.";
export const OFFLINE = "Sem internet. O rascunho continua sendo salvo neste celular.";
