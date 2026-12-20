// Estados e textos das telas de pasta (SPEC-002, US1 e US6; frames ARQ 02.01 a
// 02.16 e 02.49). Só escolhe a tela pela resposta do servidor: quem decide o
// acesso é o Serviço de Arquivos (ADR-054; princípio VIII).

export const FOLDER_NAME_MAX_LENGTH = 120;
export const FOLDER_PAGE_SIZE = 50;

export const FOLDER_LOAD_STATES = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  DENIED: "denied",
  NOT_FOUND: "notFound",
  FORBIDDEN: "forbidden",
});

/** Estado da tela a partir do erro de uma operação de pasta. */
export function folderErrorState(error) {
  switch (error?.code) {
    case "FOLDER_ACCESS_DENIED":
      return { state: FOLDER_LOAD_STATES.DENIED, reason: error.details?.reason ?? "folderAccess" };
    case "FOLDER_NOT_FOUND":
      return { state: FOLDER_LOAD_STATES.NOT_FOUND };
    case "FORBIDDEN":
      return { state: FOLDER_LOAD_STATES.FORBIDDEN };
    default:
      return { state: FOLDER_LOAD_STATES.ERROR };
  }
}

/** "do Financeiro" ou "do Hotel Batel" (ARQ 02.01). */
export function describeOwnerShort(ownerUnit) {
  const name = ownerUnit?.sectorName ?? ownerUnit?.propertyName;
  return name ? `do ${name}` : "";
}

/** "do setor Financeiro" ou "do Hotel Batel" (ARQ 02.02 e 02.09). */
export function describeOwnerLong(ownerUnit) {
  if (ownerUnit?.sectorName) return `do setor ${ownerUnit.sectorName}`;
  return ownerUnit?.propertyName ? `do ${ownerUnit.propertyName}` : "";
}

/** Título do grupo na visão da Diretoria: "SEDE CURITIBA · FINANCEIRO" (ARQ 02.08). */
export function ownerGroupLabel(ownerUnit) {
  return [ownerUnit?.propertyName ?? ownerUnit?.propertyId, ownerUnit?.sectorName]
    .filter(Boolean)
    .join(" · ")
    .toUpperCase();
}

/** Pastas agrupadas pela unidade dona, na ordem em que aparecem. */
export function groupFoldersByOwner(folders) {
  const groups = new Map();
  for (const folder of folders) {
    const key = `${folder.ownerUnit?.propertyId}|${folder.ownerUnit?.sectorId ?? ""}`;
    if (!groups.has(key)) {
      groups.set(key, { key, label: ownerGroupLabel(folder.ownerUnit), folders: [] });
    }
    groups.get(key).folders.push(folder);
  }
  return [...groups.values()];
}

/** Nome do destino de uma concessão, como a tela de acesso o mostra. */
export function grantTargetName(grant) {
  switch (grant?.type) {
    case "role":
      return grant.roleName ?? grant.roleCode;
    case "property":
      return grant.propertyName ?? grant.propertyId;
    case "propertySector":
      return [grant.propertyName ?? grant.propertyId, grant.sectorName ?? grant.sectorId].join(" · ");
    case "user":
      return grant.userName ?? "Pessoa";
    default:
      return "";
  }
}

function joinNames(names) {
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} e ${names[names.length - 1]}`;
}

/**
 * Resumo de quem acessa, das concessões por perfil e por unidade: "RH e Hotel
 * Batel" (ARQ 02.02). Com `withExceptions`, soma as individuais vigentes: "RH, Hotel
 * Batel e 1 pessoa (exceção)" (ARQ 02.09). Sem concessão, só a unidade dona acessa.
 */
export function describeAccessSummary(grants = [], { withExceptions = false } = {}) {
  const shared = grants.filter((grant) => grant.type !== "user").map(grantTargetName);
  const people = withExceptions
    ? grants.filter((grant) => grant.type === "user" && !grant.expired).length
    : 0;
  const parts = [...shared];
  if (people) parts.push(`${people} ${people === 1 ? "pessoa" : "pessoas"} (exceção)`);
  return parts.length ? joinNames(parts) : "só a unidade dona";
}

/** Recusa local do nome, antes de chamar o servidor. O servidor confere de novo. */
export function validateFolderName(raw) {
  const name = String(raw ?? "").trim().replace(/\s+/g, " ");
  if (!name) return { name, error: "Informe o nome da pasta." };
  if (name.length > FOLDER_NAME_MAX_LENGTH) {
    return { name, error: `Use até ${FOLDER_NAME_MAX_LENGTH} caracteres.` };
  }
  return { name, error: null };
}

/** Lugar da pasta, para os textos: "Arquivos › Contratos". */
export function describeLocation(path = []) {
  return ["Arquivos", ...path.map((folder) => folder.name)].join(" › ");
}

/** Nome de onde a pasta está, para os textos curtos: "Contratos"; na raiz, "Arquivos". */
export function describeParent(path = []) {
  return path.length ? path[path.length - 1].name : "Arquivos";
}

/** ARQ 02.11: o nome já existe no mesmo nível. */
export function nameConflictMessage(name, path = []) {
  return `Já existe uma pasta "${name}" em ${describeParent(path)}. Escolha outro nome.`;
}

/**
 * Texto do pop-up "Nova pasta" (ARQ 02.10). Dentro de uma pasta, cita a unidade
 * dona, que a subpasta herda (FR-002). Na raiz, a unidade sai do vínculo oficial
 * de quem cria, que só o servidor resolve.
 */
export function describeCreateLocation(path = [], ownerUnit) {
  // O frame só desenha a subpasta; na raiz, o texto fica só com o lugar.
  if (!path.length) return "A pasta será criada em Arquivos.";
  const owner = ownerUnit?.sectorName ? `no setor ${ownerUnit.sectorName}` : ownerUnit?.propertyName
    ? `no ${ownerUnit.propertyName}`
    : "";
  return [
    `A pasta será criada em ${describeLocation(path)}${owner ? `, ${owner}` : ""}.`,
    "Quem acessa a pasta de cima não acessa esta automaticamente.",
  ].join(" ");
}

/**
 * ARQ 02.14: exclusão recusada. O contrato diz se há arquivos e se há subpastas,
 * sem as quantidades que o frame mostra.
 */
export function describeDeleteRefusal({ hasFiles, hasSubfolders } = {}) {
  const what = [hasFiles && "os arquivos", hasSubfolders && "as subpastas"].filter(Boolean);
  const remove = what.length ? `Tire ${what.join(" e ")} antes. ` : "";
  return `Só pastas vazias podem ser excluídas. ${remove}Arquivos em verificação também contam. Nada foi removido.`;
}

/** Texto do erro de criar ou renomear, pela resposta do servidor. */
export function folderFormError(error, name, path) {
  if (error?.code === "FOLDER_NAME_ALREADY_EXISTS") return nameConflictMessage(name, path);
  if (error?.code === "VALIDATION_ERROR" && error.details?.field === "name") {
    return "Revise o nome da pasta.";
  }
  return null;
}

function pad(value) {
  return String(value).padStart(2, "0");
}

/**
 * "Termina às 15:02 (faltam 58 min)" do acesso de emergência aberto (ARQ 02.40),
 * no horário do aparelho. Sem tempo restante, devolve `null`: o acesso terminou.
 */
export function describeEmergencyRemaining(expiresAt, now = Date.now()) {
  const end = Date.parse(expiresAt ?? "");
  if (!Number.isFinite(end) || end <= now) return null;
  const minutes = Math.max(1, Math.ceil((end - now) / 60000));
  const date = new Date(end);
  return `Termina às ${pad(date.getHours())}:${pad(date.getMinutes())} (faltam ${minutes} min)`;
}

/** "04/12/2026, 14:02", no fuso do aparelho (ARQ 02.44). */
export function formatEmergencyMoment(value) {
  const date = new Date(value ?? "");
  if (Number.isNaN(date.getTime())) return "";
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}, ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/**
 * Situação do acesso no detalhe (ARQ 02.44). O frame só desenha o acesso aberto:
 * "Encerrado" é o texto proposto à UX/UI para depois do prazo.
 */
export function describeEmergencyStatus(expiresAt, now = Date.now()) {
  const end = Date.parse(expiresAt ?? "");
  if (!Number.isFinite(end) || end <= now) return { active: false, label: "Encerrado" };
  return { active: true, label: `Aberto · faltam ${Math.max(1, Math.ceil((end - now) / 60000))} min` };
}

/** "do setor Financeiro" ou "de Hotel Batel", na frase do aviso (ARQ 02.44). */
function describeUnitInSentence(ownerUnit) {
  if (ownerUnit?.sectorName) return `do setor ${ownerUnit.sectorName}`;
  return ownerUnit?.propertyName ? `do ${ownerUnit.propertyName}` : "da sua unidade";
}

export function describeEmergencyLead(ownerUnit) {
  return `Aberto pelo administrador numa pasta ${describeUnitInSentence(ownerUnit)}.`;
}

export function describeEmergencyFootnote(ownerUnit) {
  return `Você recebeu este aviso porque é responsável ${describeUnitInSentence(ownerUnit)}. A abertura e os arquivos abertos ficam registrados.`;
}

/** Primeira letra maiúscula, para a linha da unidade dona ("Do setor Financeiro"). */
export function capitalize(text) {
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : text;
}
