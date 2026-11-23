// Regras de interface do convite de funcionário (FEAT-USER-012 e seção 5 da
// Especificação de UX/UI — Usuários). O servidor valida de novo tudo o que
// está aqui; o formulário só evita enviar o que seria recusado e traduz as
// respostas para as mensagens dos frames.

import {
  EMAIL_PATTERN,
  MIN_ADMISSION_DATE,
  normalizeEmail,
  todayIsoDate,
} from "@/services/users/user-input";

export { normalizeEmail };

export const INVITATION_FIELDS = Object.freeze({
  EMAIL: "email",
  PROPERTY: "propertyId",
  SECTOR: "sectorId",
  JOB_TITLE: "jobTitleId",
  ADMISSION_DATE: "admissionDate",
});

export const EMPTY_INVITATION_VALUES = Object.freeze({
  email: "",
  propertyId: "",
  sectorId: "",
  jobTitleId: "",
  // Como digitado, `dd/mm/aaaa`.
  admissionDate: "",
});

// Mensagens dos campos, usadas na validação local e nas recusas do servidor.
const MESSAGES = Object.freeze({
  email: "Informe um e-mail válido.",
  propertyId: "Selecione a propriedade.",
  admissionDate: "Informe uma data entre 01/01/2000 e hoje.",
});

/** Máscara `dd/mm/aaaa` enquanto a pessoa digita. */
export function maskDate(text) {
  const digits = String(text ?? "").replace(/\D/g, "").slice(0, 8);

  return [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4, 8)]
    .filter(Boolean)
    .join("/");
}

/** `dd/mm/aaaa` → `AAAA-MM-DD`, ou `null` se não for uma data que existe. */
export function parseDisplayDate(text) {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(text ?? "").trim());
  if (!match) return null;

  const [, day, month, year] = match.map(Number);
  const date = new Date(year, month - 1, day);
  const exists =
    date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day;

  return exists ? `${match[3]}-${match[2]}-${match[1]}` : null;
}

/**
 * Valores iniciais com o que o escopo da permissão fixa já preenchido.
 */
export function applyInvitationScope(values, scope = {}) {
  return {
    ...values,
    propertyId: scope.propertyId ?? values.propertyId,
    sectorId: scope.sectorId ?? values.sectorId,
  };
}

/** Campos que o escopo trava; eles não abrem a lista de opções. */
export function getLockedFields(scope = {}) {
  return {
    propertyId: Boolean(scope.propertyId),
    sectorId: Boolean(scope.sectorId),
  };
}

/** Texto do aviso de campos travados, ajustado ao que está travado. */
export function describeLockedFields(scope = {}) {
  if (scope.propertyId && scope.sectorId) {
    return "Você só pode convidar para a propriedade e o setor do seu escopo.";
  }
  if (scope.propertyId) return "Você só pode convidar para a propriedade do seu escopo.";
  if (scope.sectorId) return "Você só pode convidar para o setor do seu escopo.";

  return "";
}

/**
 * Trocar a propriedade limpa setor e cargo; trocar o setor limpa o cargo
 * (seção 5.1). O que está travado pelo escopo nunca é limpo.
 */
export function changeInvitationField(values, field, value, scope = {}) {
  const next = { ...values, [field]: value };

  if (field === INVITATION_FIELDS.PROPERTY && value !== values.propertyId) {
    if (!scope.sectorId) next.sectorId = "";
    next.jobTitleId = "";
  }
  if (field === INVITATION_FIELDS.SECTOR && value !== values.sectorId) {
    next.jobTitleId = "";
  }
  if (field === INVITATION_FIELDS.ADMISSION_DATE) next.admissionDate = maskDate(value);

  return next;
}

/** Opções de setor e cargo conforme o que já foi escolhido. */
export function getInvitationChoices(properties = [], values) {
  const property = properties.find((item) => item.id === values.propertyId);
  const sector = property?.sectors.find((item) => item.id === values.sectorId);
  const toOption = (item) => ({ label: item.name, value: item.id });

  return {
    properties: properties.map(toOption),
    sectors: (property?.sectors ?? []).map(toOption),
    jobTitles: (sector?.jobTitles ?? []).map(toOption),
    property,
    sector,
    jobTitle: sector?.jobTitles.find((item) => item.id === values.jobTitleId),
  };
}

/**
 * Erros de campo antes do envio, com as mensagens do USR 02.8 e as propostas
 * da seção 5.1. Objeto vazio quando está tudo certo.
 */
export function validateInvitationForm(values, { today = todayIsoDate() } = {}) {
  const errors = {};

  if (!EMAIL_PATTERN.test(normalizeEmail(values.email))) {
    errors.email = MESSAGES.email;
  }
  if (!values.propertyId) errors.propertyId = MESSAGES.propertyId;
  if (!values.sectorId) errors.sectorId = "Selecione o setor.";
  if (!values.jobTitleId) errors.jobTitleId = "Selecione o cargo.";

  if (!String(values.admissionDate ?? "").trim()) {
    errors.admissionDate = "Informe a data de admissão.";
  } else {
    const isoDate = parseDisplayDate(values.admissionDate);

    if (!isoDate || isoDate < MIN_ADMISSION_DATE || isoDate > today) {
      errors.admissionDate = MESSAGES.admissionDate;
    }
  }

  return errors;
}

/**
 * Se a data pede a confirmação do USR 02.4: o ano é diferente do atual. O
 * aviso é do cliente; o contrato não o exige.
 */
export function requiresAdmissionYearConfirmation(displayDate, { today = todayIsoDate() } = {}) {
  const isoDate = parseDisplayDate(displayDate);

  return Boolean(isoDate) && isoDate.slice(0, 4) !== today.slice(0, 4);
}

/** Corpo do `inviteUser`: só os cinco dados, sem gestor nem senha. */
export function toInvitationInput(values) {
  return {
    email: normalizeEmail(values.email),
    officialLink: {
      propertyId: values.propertyId,
      sectorId: values.sectorId,
      jobTitleId: values.jobTitleId,
    },
    admissionDate: parseDisplayDate(values.admissionDate),
  };
}

/** Se há algo preenchido além do que o escopo já trouxe. */
export function isInvitationDirty(values, initialValues) {
  return Object.keys(EMPTY_INVITATION_VALUES).some(
    (key) => String(values[key] ?? "") !== String(initialValues[key] ?? ""),
  );
}

// `details.field` do contrato → campo do formulário.
const CONTRACT_FIELDS = Object.freeze({
  email: INVITATION_FIELDS.EMAIL,
  "officialLink.propertyId": INVITATION_FIELDS.PROPERTY,
  "officialLink.sectorId": INVITATION_FIELDS.SECTOR,
  "officialLink.jobTitleId": INVITATION_FIELDS.JOB_TITLE,
  admissionDate: INVITATION_FIELDS.ADMISSION_DATE,
});

// Mensagem de `VALIDATION_ERROR` por campo. O servidor só diz qual campo foi
// recusado; setor e cargo trazem os textos propostos para vínculo incompatível.
const SERVER_VALIDATION_MESSAGES = Object.freeze({
  ...MESSAGES,
  sectorId: "Este setor não está ativo nesta propriedade.",
  jobTitleId: "Este cargo não pertence ao setor escolhido.",
});

export const INVITATION_FEEDBACK = Object.freeze({
  FIELD: "field",
  UNAVAILABLE: "unavailable",
  FORBIDDEN: "forbidden",
});

/**
 * Como a tela reage a uma recusa do `inviteUser` (seções 5.3 e 5.4).
 *
 * - `field`: destaca o campo com `message`; `tone` "warning" é o destaque de
 *   aviso dos frames USR 02.9 e 02.10.
 * - `unavailable`: o alerta "Não foi possível enviar o convite", com o botão
 *   "Tentar novamente". Vale também para a falha de conexão.
 * - `forbidden`: o pop-up do USR 07.1.
 */
/**
 * Tira o erro do campo editado e o dos campos que a edição mudou. Trocar a
 * propriedade ou o setor limpa os campos que dependem dele, e o erro de um
 * campo limpo, como o do cargo sem perfil, sai junto. Devolve o mesmo objeto
 * quando nada sai.
 */
export function clearChangedFieldErrors(errors, field, previous, next) {
  const stale = Object.keys(errors).filter(
    (key) => key === field || previous[key] !== next[key],
  );
  if (stale.length === 0) return errors;

  return Object.fromEntries(Object.entries(errors).filter(([key]) => !stale.includes(key)));
}

export function getInvitationErrorFeedback(error) {
  switch (error?.code) {
    case "USER_EMAIL_ALREADY_IN_USE":
      return {
        type: INVITATION_FEEDBACK.FIELD,
        field: INVITATION_FIELDS.EMAIL,
        tone: "error",
        message: "Este e-mail já tem um acesso na rede.",
      };
    case "USER_INVITATION_ALREADY_PENDING":
      return {
        type: INVITATION_FEEDBACK.FIELD,
        field: INVITATION_FIELDS.EMAIL,
        tone: "warning",
        message: "Já existe um convite pendente para este e-mail.",
        showPendingInvitationsLink: true,
      };
    case "USER_EMAIL_BELONGS_TO_INACTIVE_USER":
      return {
        type: INVITATION_FEEDBACK.FIELD,
        field: INVITATION_FIELDS.EMAIL,
        tone: "warning",
        message: "Este e-mail pertence a um usuário inativo.",
        hint: "Para devolver o acesso, reative o usuário em vez de convidar de novo.",
      };
    case "VALIDATION_ERROR": {
      const field = CONTRACT_FIELDS[error.details?.field];

      if (field) {
        return {
          type: INVITATION_FEEDBACK.FIELD,
          field,
          tone: "error",
          message: SERVER_VALIDATION_MESSAGES[field],
        };
      }

      return { type: INVITATION_FEEDBACK.UNAVAILABLE };
    }
    case "JOB_TITLE_WITHOUT_ROLES":
      // Seção 5.6 da especificação de UX/UI de Usuários: repetir o envio seria
      // recusado de novo, então a recusa vai para o cargo, e não para o alerta
      // de conexão. O link para os perfis do cargo depende da permissão, que a
      // tela confere.
      return {
        type: INVITATION_FEEDBACK.FIELD,
        field: INVITATION_FIELDS.JOB_TITLE,
        tone: "error",
        message:
          "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos.",
        showJobTitleRolesLink: true,
      };
    case "FORBIDDEN":
      return { type: INVITATION_FEEDBACK.FORBIDDEN };
    default:
      // `SERVICE_UNAVAILABLE`, falha de conexão ou qualquer outra resposta: o
      // convite não foi enviado e pode ser enviado de novo.
      return { type: INVITATION_FEEDBACK.UNAVAILABLE };
  }
}
