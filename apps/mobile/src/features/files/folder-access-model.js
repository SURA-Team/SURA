// Estados e textos das telas de acesso (SPEC-002, US2 e US3; frames ARQ 02.17 a
// 02.34). A tela só organiza o que o servidor devolve: quem pode dar ou tirar
// acesso é decidido pelo Serviço de Arquivos (ADR-054; princípio VIII).

import { maskDate, parseDisplayDate } from "@/features/files/file-list-model";

export const GRANT_KINDS = Object.freeze({ ROLE: "role", UNIT: "unit", PERSON: "person" });

export const ACCESS_LOAD_STATES = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  DENIED: "denied",
});

export const GRANT_REASON_MAX_LENGTH = 500;

export const INDIVIDUAL_GRANT_ERRORS = Object.freeze({
  user: "Escolha a pessoa.",
  reason: "Informe o motivo do acesso.",
  reasonTooLong: `Use no máximo ${GRANT_REASON_MAX_LENGTH} caracteres.`,
  expiresAt: "Informe até quando o acesso vale.",
  invalidDate: "Informe a data no formato dd/mm/aaaa.",
  pastDate: "Informe uma data a partir de hoje.",
});

export { maskDate };

/** Tipo da concessão na tela: perfil, unidade (propriedade ou setor) ou pessoa. */
export function grantKind(grant) {
  if (grant?.type === "role") return GRANT_KINDS.ROLE;
  if (grant?.type === "user") return GRANT_KINDS.PERSON;
  return GRANT_KINDS.UNIT;
}

/** Concessões em "Por perfil", "Por unidade" e "Por pessoa (exceção)" (ARQ 02.17). */
export function groupGrants(grants = []) {
  return {
    roles: grants.filter((grant) => grantKind(grant) === GRANT_KINDS.ROLE),
    units: grants.filter((grant) => grantKind(grant) === GRANT_KINDS.UNIT),
    people: grants.filter((grant) => grantKind(grant) === GRANT_KINDS.PERSON),
  };
}

/** "31/12/2026", na data local. */
export function formatGrantDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (number) => String(number).padStart(2, "0");
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`;
}

/**
 * A sede, entre as propriedades de `getFolderGrantOptions`. Com mais de uma, nenhuma é
 * "a sede": os setores ficam com o nome da propriedade, para não serem confundidos.
 */
function findHeadquartersId(properties = []) {
  const headquarters = properties.filter((property) => property.type === "headquarters");
  return headquarters.length === 1 ? headquarters[0].propertyId : null;
}

/** "Setor da sede" ou "Setor · Hotel Batel" (ARQ 02.17 e 02.22). */
function describeSectorUnit({ propertyId, propertyName }, headquartersId) {
  return propertyId === headquartersId ? "Setor da sede" : `Setor · ${propertyName ?? propertyId}`;
}

/**
 * Título e linha de apoio de uma concessão na lista (ARQ 02.17 e 02.34). A concessão não
 * diz o tipo da propriedade: sem `properties`, o setor da sede fica com o nome dela.
 *
 * @param {object[]} [properties] propriedades de `getFolderGrantOptions`.
 */
export function describeGrant(grant, properties) {
  switch (grant?.type) {
    case "role":
      return { title: grant.roleName ?? grant.roleCode, subtitle: "Perfil" };
    case "property":
      return { title: grant.propertyName ?? grant.propertyId, subtitle: "Propriedade" };
    case "propertySector":
      return {
        title: grant.sectorName ?? grant.sectorId,
        subtitle: describeSectorUnit(grant, findHeadquartersId(properties)),
      };
    case "user": {
      const date = formatGrantDate(grant.expiresAt);
      const when = grant.expired ? `Venceu em ${date}` : `Até ${date}`;
      return {
        title: grant.userName ?? "Pessoa",
        subtitle: [when, grant.reason].filter(Boolean).join(" · "),
      };
    }
    default:
      return { title: "", subtitle: "" };
  }
}

/** "Financeiro" ou "Hotel Batel": o nome curto da unidade dona. */
export function ownerShortName(ownerUnit) {
  if (!ownerUnit) return "";
  return ownerUnit.sectorId
    ? (ownerUnit.sectorName ?? ownerUnit.sectorId)
    : (ownerUnit.propertyName ?? ownerUnit.propertyId);
}

/** Quadro da unidade dona no topo da tela de acesso (ARQ 02.17). */
export function describeOwnerNotice(ownerUnit) {
  const short = ownerShortName(ownerUnit);
  const title = ownerUnit?.sectorId
    ? `Pasta do setor ${short} (${ownerUnit.propertyName ?? ownerUnit.propertyId})`
    : `Pasta da propriedade ${short}`;
  return {
    title,
    description: `Os responsáveis do ${short} e a Diretoria sempre têm acesso. Cada pessoa só faz o que o perfil dela permite.`,
  };
}

/** Aviso de quem só vê a lista (ARQ 02.21, US2-c3). */
export function describeReadOnlyNotice(ownerUnit) {
  return `Você pode ver quem acessa, mas só os responsáveis do ${ownerShortName(ownerUnit)} dão ou tiram acesso.`;
}

/** Texto da confirmação da retirada, sem a contagem de pessoas (ARQ 02.23, `DEC-066` q2). */
export function describeRevokeConfirmation(grant, targetName) {
  const { title } = describeGrant(grant);
  const effect =
    grant?.type === "role"
      ? `Quem tem o perfil ${title} deixa de acessar ${targetName}.`
      : grant?.type === "user"
        ? `${title} deixa de acessar ${targetName}.`
        : `Quem é de ${title} deixa de acessar ${targetName}.`;
  return {
    title: `Retirar o acesso ${grant?.type === "user" ? "de" : "do"} ${title}?`,
    description: `${effect} Subpastas e arquivos com acesso próprio não mudam.`,
  };
}

// --- Rascunho da tela: concessões a criar e a retirar até "Salvar acesso" ---

export const EMPTY_ACCESS_DRAFT = Object.freeze({ added: [], removed: [] });

/** Chave que identifica o destino de uma concessão, para não repetir o mesmo. */
export function grantTargetKey(grant) {
  return [grant.type, grant.roleCode, grant.propertyId, grant.sectorId, grant.userId]
    .map((part) => part ?? "")
    .join("|");
}

/** Concessões como a tela as mostra: as salvas, menos as retiradas, mais as novas. */
export function applyAccessDraft(grants = [], draft = EMPTY_ACCESS_DRAFT) {
  const removed = new Set(draft.removed);
  return [...grants.filter((grant) => !removed.has(grant.id)), ...draft.added];
}

export function hasDraftChanges(draft = EMPTY_ACCESS_DRAFT) {
  return draft.added.length > 0 || draft.removed.length > 0;
}

/** Junta ao rascunho as concessões escolhidas na folha "Dar acesso" (ARQ 02.22). */
export function addToDraft(draft, grants, current = []) {
  const present = new Set(applyAccessDraft(current, draft).map(grantTargetKey));
  const fresh = grants.filter((grant) => !present.has(grantTargetKey(grant)));
  return { ...draft, added: [...draft.added, ...fresh] };
}

/** Tira do rascunho uma concessão: a nova some; a salva fica marcada para retirar. */
export function removeFromDraft(draft, grant) {
  if (draft.added.some((entry) => entry.draftId === grant.draftId && grant.draftId)) {
    return { ...draft, added: draft.added.filter((entry) => entry.draftId !== grant.draftId) };
  }
  return { ...draft, removed: [...draft.removed, grant.id] };
}

/** Corpo de `createFolderGrant` ou `createFileGrant` para uma concessão do rascunho. */
export function toGrantInput(grant) {
  switch (grant.type) {
    case "role":
      return { type: "role", roleCode: grant.roleCode };
    case "property":
      return { type: "property", propertyId: grant.propertyId };
    case "propertySector":
      return { type: "propertySector", propertyId: grant.propertyId, sectorId: grant.sectorId };
    default:
      return null;
  }
}

/**
 * Aplica o rascunho, um pedido por vez: primeiro as retiradas, depois as novas
 * concessões. Para no primeiro erro e devolve o que ainda falta salvar, para a
 * tela manter as escolhas marcadas (ARQ 02.25).
 */
export async function saveAccessDraft(draft, { createGrant, deleteGrant }) {
  const removed = [...draft.removed];
  const added = [...draft.added];
  while (removed.length) {
    try {
      await deleteGrant(removed[0]);
      removed.shift();
    } catch (error) {
      return { error, remaining: { added, removed } };
    }
  }
  while (added.length) {
    try {
      await createGrant(toGrantInput(added[0]));
      added.shift();
    } catch (error) {
      // Já concedido por outra pessoa enquanto a tela estava aberta: nada a fazer.
      if (error?.code === "ACCESS_GRANT_ALREADY_EXISTS") {
        added.shift();
        continue;
      }
      return { error, remaining: { added, removed } };
    }
  }
  return { error: null, remaining: EMPTY_ACCESS_DRAFT };
}

// --- Folha "Dar acesso" (ARQ 02.22) ---

/** Perfis que ainda podem receber acesso, filtrados pela busca. */
export function roleChoices(options, current = [], search = "") {
  const present = new Set(current.map(grantTargetKey));
  const query = normalize(search);
  return (options?.roles ?? [])
    .map((role) => ({
      key: `role:${role.roleCode}`,
      title: role.roleName,
      subtitle: "Perfil",
      grant: { type: "role", roleCode: role.roleCode, roleName: role.roleName },
    }))
    .filter((choice) => !present.has(grantTargetKey(choice.grant)))
    .filter((choice) => !query || normalize(choice.title).includes(query));
}

/** Propriedades e setores que ainda podem receber acesso, filtrados pela busca. */
export function unitChoices(options, current = [], search = "") {
  const present = new Set(current.map(grantTargetKey));
  const query = normalize(search);
  const headquartersId = findHeadquartersId(options?.properties);
  const choices = [];
  for (const property of options?.properties ?? []) {
    choices.push({
      key: `property:${property.propertyId}`,
      title: property.propertyName,
      subtitle: "Propriedade",
      grant: {
        type: "property",
        propertyId: property.propertyId,
        propertyName: property.propertyName,
      },
    });
    for (const sector of property.sectors ?? []) {
      choices.push({
        key: `sector:${property.propertyId}:${sector.sectorId}`,
        title: sector.sectorName,
        subtitle: describeSectorUnit(property, headquartersId),
        grant: {
          type: "propertySector",
          propertyId: property.propertyId,
          propertyName: property.propertyName,
          sectorId: sector.sectorId,
          sectorName: sector.sectorName,
        },
      });
    }
  }
  return choices
    .filter((choice) => !present.has(grantTargetKey(choice.grant)))
    .filter(
      (choice) =>
        !query ||
        // O nome da propriedade acha também o setor da sede, que não o mostra.
        [choice.title, choice.subtitle, choice.grant.propertyName].some((text) =>
          normalize(text).includes(query),
        ),
    );
}

/** "Dar acesso a 1 unidade", "Dar acesso a 2 perfis" (ARQ 02.22). */
export function describeGrantButton(kind, count) {
  if (!count) return "Dar acesso";
  const noun =
    kind === GRANT_KINDS.ROLE
      ? count === 1
        ? "perfil"
        : "perfis"
      : count === 1
        ? "unidade"
        : "unidades";
  return `Dar acesso a ${count} ${noun}`;
}

/** Texto de apoio de cada aba da folha (ARQ 02.22 e ARQ 02.29). */
export function describeGrantTab(kind, targetName) {
  switch (kind) {
    case GRANT_KINDS.ROLE:
      return `Quem tem o perfil passa a acessar ${targetName}. As subpastas precisam de acesso próprio.`;
    case GRANT_KINDS.UNIT:
      return `Toda a unidade passa a acessar ${targetName}. As subpastas precisam de acesso próprio.`;
    default:
      return "Use só como exceção. O normal é dar acesso por perfil ou por unidade.";
  }
}

// --- Acesso individual (ARQ 02.29 a 02.34) ---

/** Fim do dia local de uma data dd/mm/aaaa: o acesso vale o dia inteiro. */
export function endOfDisplayDate(text) {
  const date = parseDisplayDate(text);
  if (!date) return null;
  return new Date(date.getFullYear(), date.getMonth(), date.getDate(), 23, 59, 59);
}

/** Limite do calendário da validade: vale até o fim do dia, então hoje ainda serve. */
export function getGrantDateLimits(now = new Date()) {
  return { minimumDate: now };
}

/**
 * Confere o formulário antes de chamar o servidor, que confere de novo (US3-c2):
 * devolve os erros por campo, ou o corpo de `createFolderGrant` do tipo `user`.
 */
export function validateIndividualGrant({ user, reason, expiresAt }, now = new Date()) {
  const errors = {};
  if (!user?.id) errors.user = INDIVIDUAL_GRANT_ERRORS.user;
  const trimmed = String(reason ?? "").trim();
  if (!trimmed) errors.reason = INDIVIDUAL_GRANT_ERRORS.reason;
  else if (trimmed.length > GRANT_REASON_MAX_LENGTH) errors.reason = INDIVIDUAL_GRANT_ERRORS.reasonTooLong;
  const text = String(expiresAt ?? "").trim();
  const end = endOfDisplayDate(text);
  if (!text) errors.expiresAt = INDIVIDUAL_GRANT_ERRORS.expiresAt;
  else if (!end) errors.expiresAt = INDIVIDUAL_GRANT_ERRORS.invalidDate;
  else if (end <= now) errors.expiresAt = INDIVIDUAL_GRANT_ERRORS.pastDate;
  if (Object.keys(errors).length) return { errors };
  return {
    errors: null,
    input: { type: "user", userId: user.id, reason: trimmed, expiresAt: end.toISOString() },
  };
}

/** Erro de campo devolvido pelo servidor (HTTP 400), no formato do formulário. */
export function individualGrantServerErrors(error) {
  if (error?.code !== "VALIDATION_ERROR") return null;
  const field = error.details?.field ?? error.details?.fields?.[0];
  if (field === "reason") return { reason: INDIVIDUAL_GRANT_ERRORS.reason };
  if (field === "expiresAt") return { expiresAt: INDIVIDUAL_GRANT_ERRORS.pastDate };
  if (field === "userId") return { user: INDIVIDUAL_GRANT_ERRORS.user };
  return null;
}

/** "Recepcionista · Hotel Batel", do vínculo oficial da pessoa. */
export function describePerson(user) {
  const link = user?.officialLink;
  return [link?.jobTitle?.name, link?.property?.name].filter(Boolean).join(" · ");
}

/** Mensagem de sucesso do acesso individual (ARQ 02.33). */
export function describeIndividualGranted(grant, userName) {
  return `Acesso de ${grant.userName ?? userName} válido até ${formatGrantDate(grant.expiresAt)}.`;
}

function normalize(text) {
  return String(text ?? "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .trim();
}
