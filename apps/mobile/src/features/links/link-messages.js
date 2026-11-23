// Textos e regras de tela do menu Vínculos, do Conteúdo e Mensagens — Vínculos
// e da Especificação de UX/UI — Vínculos (TASK-UX-016 e TASK-ORG-018). Sem
// estado e sem chamadas: as telas usam estas funções e os testes as exercitam
// direto. Nenhuma mensagem mostra código de permissão, de perfil, de escopo ou o
// código interno de cargo (ADR-019, RN-ORG-109 e RN-ORG-110).

export function countLabel(count, singular, plural) {
  return `${count} ${count === 1 ? singular : plural}`;
}

// Nomes dos tipos de propriedade em Vínculos: "Sede" e "Hotéis" (VINC 03.1).
const PROPERTY_TYPE_LINK_LABELS = Object.freeze({
  headquarters: "Sede",
  hotel: "Hotéis",
});

export function getPropertyTypeLinkLabel(type) {
  return PROPERTY_TYPE_LINK_LABELS[type] ?? "Tipo não informado";
}

/** As duas seleções têm os mesmos itens, em qualquer ordem. */
export function isSameSelection(a = [], b = []) {
  const left = new Set(a);
  const right = new Set(b);

  return left.size === right.size && [...left].every((id) => right.has(id));
}

/** "3 de 21 selecionados". */
export function formatSelectionCounter(selectedCount, total) {
  return `${selectedCount} de ${total} ${selectedCount === 1 ? "selecionado" : "selecionados"}`;
}

/**
 * Itens que a seleção oferece: os disponíveis (ativos) e, para não serem
 * retirados sem que a pessoa veja, os já vinculados mesmo fora dessa lista.
 * Ordem por nome.
 */
export function buildChoices({ available = [], current = [] } = {}) {
  const byId = new Map();

  [...available, ...current].forEach((item) => {
    if (!byId.has(item.id)) byId.set(item.id, { id: item.id, name: item.name });
  });

  return [...byId.values()].sort((a, b) =>
    a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }),
  );
}

/** O que a outra pessoa mudou na lista, depois do HTTP 412 e da recarga. */
export function describeListChanges(before = [], after = [], noun = "Itens") {
  const beforeIds = new Set(before.map((item) => item.id));
  const afterIds = new Set(after.map((item) => item.id));
  const added = after.filter((item) => !beforeIds.has(item.id)).map((item) => item.name);
  const removed = before.filter((item) => !afterIds.has(item.id)).map((item) => item.name);
  const parts = [];

  if (added.length > 0) parts.push(`incluídos: ${added.join(", ")}`);
  if (removed.length > 0) parts.push(`retirados: ${removed.join(", ")}`);

  return parts.length > 0
    ? `${noun} ${parts.join("; ")}. A lista já mostra a versão mais recente.`
    : "A lista já mostra a versão mais recente.";
}

// Seção 3.2 das Mensagens: aviso acima da lista com HTTP 412 (VINC 11.1 e 11.2).
export const CONFLICT_TITLE = "Esta lista foi alterada";

export function conflictDescription(subject) {
  return `Outra pessoa alterou ${subject} enquanto você editava. Recarregue para ver a versão mais recente.`;
}

// Seção 3.3 das Mensagens: erro de gravação, acima da seleção.
export const SAVE_ERROR_MESSAGES = Object.freeze({
  propertyTypeSectors: "Não foi possível salvar os setores do tipo. Tente novamente em instantes.",
  sectorJobTitles: "Não foi possível salvar os cargos do setor. Tente novamente em instantes.",
  jobTitleRoles:
    "Não foi possível salvar os perfis do cargo. Nada foi alterado. Tente novamente em instantes.",
  jobTitleParent:
    "Não foi possível salvar o cargo superior. Nada foi alterado. Tente novamente em instantes.",
  rolePermissions:
    "Não foi possível salvar as permissões do perfil. Nada foi alterado. Tente novamente em instantes.",
});

/** "4 ocupantes e 1 convite pendente", sem a parte zerada (princípio 4). */
function occupantsOf(jobTitle) {
  const parts = [];

  if (jobTitle.linkedUsersCount > 0) {
    parts.push(countLabel(jobTitle.linkedUsersCount, "ocupante", "ocupantes"));
  }
  if (jobTitle.pendingInvitationsCount > 0) {
    parts.push(
      countLabel(jobTitle.pendingInvitationsCount, "convite pendente", "convites pendentes"),
    );
  }

  return parts.join(" e ");
}

/**
 * `JOB_TITLE_HAS_LINKED_USERS` na retirada de cargo do setor (seção 5.1 das
 * Mensagens e VINC 12.2), a partir de `details.jobTitles`.
 */
export function describeBlockedJobTitles(details) {
  const jobTitles = Array.isArray(details?.jobTitles) ? details.jobTitles : [];

  if (jobTitles.length === 1) {
    const [jobTitle] = jobTitles;
    const occupants = occupantsOf(jobTitle);

    return {
      title: "Não é possível retirar o cargo",
      description: `${jobTitle.name} tem ${occupants || "ocupantes ou convites pendentes"} neste setor. Transfira os ocupantes e cancele os convites antes de retirar. Nenhuma alteração foi feita.`,
    };
  }

  const list = jobTitles
    .map((jobTitle) => {
      const occupants = occupantsOf(jobTitle);
      return occupants ? `${jobTitle.name}: ${occupants}` : jobTitle.name;
    })
    .join("\n");

  return {
    title: "Não é possível retirar os cargos",
    description: `Alguns cargos têm ocupantes ou convites pendentes neste setor. Transfira os ocupantes e cancele os convites antes de retirar. Nenhuma alteração foi feita.${list ? `\n\n${list}` : ""}`,
  };
}

/** Recusas dos cargos do setor sem pop-up (seção 5.1 das Mensagens). */
export function sectorJobTitlesErrorMessage(error) {
  if (error?.code === "SECTOR_ALREADY_INACTIVE") {
    return "Este setor está inativo e não recebe cargos. Nenhuma alteração foi feita.";
  }

  if (error?.code === "VALIDATION_ERROR" || error?.status === 400) {
    return "Um dos cargos selecionados não existe mais ou foi inativado. Nenhuma alteração foi feita. Atualize a lista e tente de novo.";
  }

  return SAVE_ERROR_MESSAGES.sectorJobTitles;
}

// Seção 6.1 das Mensagens: perfil do cargo, no singular pela decisão de Eduardo
// Kipper de 2026-10-22 (um perfil por cargo).
export const JOB_TITLE_ROLES_NOTE =
  "O perfil vale para os próximos convites e transferências. Quem já ocupa o cargo mantém os perfis que tem.";
export const JOB_TITLE_WITHOUT_ROLES_MESSAGE = "Selecione um perfil para o cargo.";
export const JOB_TITLE_HAS_NO_ROLES_NOTICE =
  "Este cargo ainda não tem perfil e não pode receber convites. Selecione um perfil e salve.";
export const JOB_TITLE_WITHOUT_ROLES_LABEL = "Sem perfil";

/**
 * Cargo gravado com mais de um perfil, que o ADR-030 permite, na tela que
 * escolhe um só. Texto provisório: as Mensagens não o preveem.
 */
export function describeMultipleRoles(count) {
  return `Este cargo tem ${count} perfis. Ao salvar, ele fica só com o perfil escolhido.`;
}

export function jobTitleRolesErrorMessage(error) {
  if (error?.code === "VALIDATION_ERROR" && error?.details?.field === "jobTitleId") {
    return "Este cargo não existe mais ou foi inativado. Nada foi alterado. Volte à lista e tente de novo.";
  }

  return SAVE_ERROR_MESSAGES.jobTitleRoles;
}

// Seção 6.2 das Mensagens: cargo superior. O texto do ciclo corrige o VINC 13.1.
export const NO_PARENT_LABEL = "Sem cargo superior";
export const PARENT_IS_SELF_MESSAGE = "Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.";
export const PARENT_CYCLE_MESSAGE =
  "Este cargo está abaixo do cargo que você está editando. Escolha um cargo que não esteja abaixo dele.";
export const PARENT_INACTIVE_MESSAGE = "Esse cargo está inativo. Escolha um cargo ativo.";

/**
 * Mensagem do campo "Cargo superior" para a recusa do servidor, ou `null`
 * quando a recusa vai para o aviso de erro de gravação.
 */
export function parentFieldError(error, { jobTitleId, parentJobTitleId }) {
  if (error?.code === "JOB_TITLE_HIERARCHY_CYCLE") return PARENT_CYCLE_MESSAGE;

  if (error?.code === "VALIDATION_ERROR" && error?.details?.field === "parentJobTitleId") {
    return parentJobTitleId === jobTitleId ? PARENT_IS_SELF_MESSAGE : PARENT_INACTIVE_MESSAGE;
  }

  return null;
}

/** "Cargo superior: Gerente Geral" ou "Sem cargo superior" (VINC 05.1). */
export function describeParent(parentName) {
  return parentName ? `Cargo superior: ${parentName}` : NO_PARENT_LABEL;
}

// Seção 7.1 das Mensagens: permissões do perfil.
export const ADMIN_ROLE_NOTICE =
  "O perfil Administrador tem todas as permissões do SURA, inclusive as que forem criadas depois. Elas não podem ser editadas.";
export const ROLE_PERMISSIONS_REJECTED_MESSAGE =
  "Uma das permissões ou dos alcances escolhidos não está mais disponível. Nenhuma alteração foi feita. Atualize a tela e tente de novo.";

export function rolePermissionsErrorMessage(error) {
  if (error?.code === "VALIDATION_ERROR" || error?.status === 400) {
    return ROLE_PERMISSIONS_REJECTED_MESSAGE;
  }

  return SAVE_ERROR_MESSAGES.rolePermissions;
}

// Grupos pelo prefixo do serviço que declarou a permissão, na ordem da seção 7.1.
const MODULE_LABELS = Object.freeze({
  auth: "Autenticação e acessos",
  structures: "Estrutura organizacional",
  users: "Usuários",
  files: "Arquivos",
});

// Prefixo sem rótulo nas Mensagens: o grupo fica com um nome genérico, para o
// prefixo técnico não aparecer na tela.
const OTHER_MODULE_LABEL = "Outros módulos";

export const UNRESTRICTED_SCOPE = "";

export const SCOPE_LABELS = Object.freeze({
  [UNRESTRICTED_SCOPE]: "Sem restrição",
  self: "Só a própria pessoa",
  team: "A equipe da pessoa",
  sector: "O setor da pessoa",
  property: "A propriedade da pessoa",
  managementChain: "As pessoas abaixo dela na gestão",
});

/** "Sem restrição" e os escopos que a permissão aceita (`allowedScopes`). */
export function scopeOptionsOf(permission) {
  return [UNRESTRICTED_SCOPE, ...(permission.allowedScopes ?? [])]
    .filter((scope) => scope in SCOPE_LABELS)
    .map((scope) => ({ label: SCOPE_LABELS[scope], value: scope }));
}

/**
 * O catálogo agrupado pelo módulo que declarou cada permissão, na ordem da
 * seção 7.1, com as permissões pela descrição.
 */
export function groupPermissionsByModule(catalog = []) {
  const order = Object.keys(MODULE_LABELS);
  const groups = new Map();

  catalog.forEach((permission) => {
    const key = permission.service in MODULE_LABELS ? permission.service : "other";
    if (!groups.has(key)) {
      groups.set(key, { key, label: MODULE_LABELS[key] ?? OTHER_MODULE_LABEL, permissions: [] });
    }
    groups.get(key).permissions.push(permission);
  });

  const rank = (key) => (order.includes(key) ? order.indexOf(key) : order.length);

  return [...groups.values()]
    .sort((a, b) => rank(a.key) - rank(b.key))
    .map((group) => ({
      ...group,
      permissions: [...group.permissions].sort((a, b) =>
        a.description.localeCompare(b.description, "pt-BR", { sensitivity: "base" }),
      ),
    }));
}

/** `{ [código]: escopo }` a partir das permissões do perfil; "" é sem restrição. */
export function toPermissionSelection(permissions = []) {
  return Object.fromEntries(
    permissions.map((item) => [item.code, item.scope ?? UNRESTRICTED_SCOPE]),
  );
}

/** A seleção na ordem do catálogo, no formato `{ code, scope? }` do contrato. */
export function toRolePermissionsInput(selection, catalog = []) {
  return catalog
    .filter((permission) => permission.code in selection)
    .map((permission) => {
      const scope = selection[permission.code];
      return scope ? { code: permission.code, scope } : { code: permission.code };
    });
}

export function isSamePermissionSelection(a = {}, b = {}) {
  const left = Object.keys(a);

  return left.length === Object.keys(b).length && left.every((code) => b[code] === a[code]);
}

/** "12 permissões" ou, no `admin`, "Todas as permissões". */
export function describeRolePermissions(role) {
  if (role.protected) return "Todas as permissões";

  return countLabel(role.permissions?.length ?? 0, "permissão", "permissões");
}
