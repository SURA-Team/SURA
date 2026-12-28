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

/**
 * Linha do card da lista de setores: "Setor do tipo Hotéis", "Setor do tipo
 * Sede" ou "Setor do tipo Hotéis e Sede", com os nomes de tipo de Vínculos
 * (VINC 04.1; seção 6.3 da Especificação de UX/UI — Vínculos). Recebe os tipos
 * de propriedade da presença; sem nenhum, devolve `fallback`.
 */
export function describeSectorTypes(propertyTypes, fallback) {
  if (!propertyTypes?.length) return fallback;
  return `Setor do tipo ${propertyTypes.map(getPropertyTypeLinkLabel).join(" e ")}`;
}

/** As duas seleções têm os mesmos itens, em qualquer ordem. */
export function isSameSelection(a = [], b = []) {
  const left = new Set(a);
  const right = new Set(b);

  return left.size === right.size && [...left].every((id) => right.has(id));
}

/**
 * Quantidade de mudanças da seleção em relação à lista carregada, para o
 * "Salvar alterações (N)" da barra fixa (FR-003 da SPEC-008): o tamanho da
 * diferença simétrica. Cada item marcado ou desmarcado conta 1, e marcar e
 * desmarcar de novo o mesmo item volta a 0.
 */
export function countSelectionChanges(savedIds = [], selectedIds = []) {
  const saved = new Set(savedIds);
  const selected = new Set(selectedIds);
  let changes = 0;

  selected.forEach((id) => {
    if (!saved.has(id)) changes += 1;
  });
  saved.forEach((id) => {
    if (!selected.has(id)) changes += 1;
  });

  return changes;
}

/** "3 de 21 selecionados". */
export function formatSelectionCounter(selectedCount, total) {
  return `${selectedCount} de ${total} ${selectedCount === 1 ? "selecionado" : "selecionados"}`;
}

/**
 * Itens que a seleção oferece: os disponíveis (ativos) e, para não serem
 * retirados sem que a pessoa veja, os já vinculados mesmo fora dessa lista.
 * Ordem por nome. A `description` do item, como os tipos de propriedade do
 * setor (VINC 08.06), é mantida.
 */
export function buildChoices({ available = [], current = [] } = {}) {
  const byId = new Map();

  [...available, ...current].forEach((item) => {
    if (byId.has(item.id)) return;
    byId.set(
      item.id,
      item.description
        ? { id: item.id, name: item.name, description: item.description }
        : { id: item.id, name: item.name },
    );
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

/**
 * Linha secundária do setor na seleção dos setores do tipo: "Hotéis", "Sede" ou
 * "Hotéis e Sede" (VINC 08.06). Recebe os tipos de propriedade da presença.
 */
export function describeSelectionPropertyTypes(propertyTypes) {
  return (propertyTypes ?? []).map(getPropertyTypeLinkLabel).join(" e ");
}

// Selos dos itens mudados nas seleções (FR-021 da SPEC-008; DEC-064 q1; VINC
// 08.07, 08.11, 08.13, 08.30 e 08.34).
export const SELECTION_BADGES = Object.freeze({
  added: "Adicionado",
  removed: "Retirado",
  created: "Novo",
});

/**
 * Selos de cada item em relação à lista carregada: `{ [id]: ["added"] }`,
 * `["removed"]` ou, no item recém-cadastrado e marcado, `["added", "created"]`.
 * O item sem mudança fica de fora.
 */
export function selectionBadges(savedIds = [], selectedIds = [], createdIds = []) {
  const saved = new Set(savedIds);
  const selected = new Set(selectedIds);
  const created = new Set(createdIds);
  const badges = {};

  selected.forEach((id) => {
    if (saved.has(id)) return;
    badges[id] = created.has(id) ? ["added", "created"] : ["added"];
  });
  saved.forEach((id) => {
    if (!selected.has(id)) badges[id] = ["removed"];
  });

  return badges;
}

// Aviso na tela depois de salvar e na volta do cadastro (VINC 08.10, 08.13,
// 08.32, 08.34 e 08.54).
export const SAVED_TOAST = "Alterações salvas.";
export const CREATED_SECTOR_TOAST = "Setor cadastrado e marcado. Salve para aplicar.";
export const CREATED_JOB_TITLE_TOAST = "Cargo cadastrado e marcado. Salve para aplicar.";

/** "Você pode ver, mas não editar, os setores deste tipo." (VINC 08.12 e 08.33). */
export function readOnlyNotice(subject) {
  return `Você pode ver, mas não editar, ${subject}.`;
}

// Aviso acima da lista com HTTP 412 (VINC 08.19 e 08.40).
export const CONFLICT_TITLE = "Esta lista foi alterada";

/** `subject`: "os setores" ou "os cargos do setor". */
export function conflictDescription(subject) {
  return `Outra pessoa mudou ${subject} enquanto você editava. Atualize a tela para ver como está agora.`;
}

// Falhas na gravação, acima da lista, com "Tentar novamente" (VINC 08.21,
// 08.22, 08.43 e 08.61).
export const SERVICE_UNAVAILABLE_TITLE = "Serviço indisponível";
export const SERVICE_UNAVAILABLE_MESSAGE =
  "O sistema não respondeu. Nada foi salvo. Tente novamente em alguns instantes.";
export const OFFLINE_SELECTION_MESSAGE =
  "Sem internet. Suas marcações continuam aqui e podem ser salvas quando a internet voltar.";
export const OFFLINE_CHOICE_MESSAGE =
  "Sem internet. Sua escolha continua aqui e pode ser salva quando a internet voltar.";

/**
 * Tipo do aviso de falha na gravação: "offline" (sem resposta), "unavailable"
 * (HTTP 503) ou `null` para as demais, que têm mensagem própria.
 */
export function saveFailureKind(error) {
  if (error?.code === "NETWORK_ERROR" || error?.status === 0) return "offline";
  if (error?.code === "SERVICE_UNAVAILABLE" || error?.status === 503) return "unavailable";
  return null;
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

/**
 * Recusas dos cargos do setor sem pop-up (seção 5.1 das Mensagens). O setor
 * inativo tem pop-up próprio (VINC 08.42).
 */
export function sectorJobTitlesErrorMessage(error) {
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

// Cargo superior: textos dos VINC 08.55 e 08.56 (D16 da SPEC-008); o do próprio
// cargo, que o frame não desenha, segue a seção 6.2 das Mensagens.
export const NO_PARENT_LABEL = "Sem cargo superior";
export const PARENT_IS_SELF_MESSAGE = "Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.";
export const PARENT_CYCLE_MESSAGE =
  "Escolha outro cargo. Este já está abaixo do cargo que você está editando.";
export const PARENT_INACTIVE_MESSAGE = "Este cargo foi inativado. Escolha outro cargo.";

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
